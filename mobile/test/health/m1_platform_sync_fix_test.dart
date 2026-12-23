// [OWNER: M1] Unit tests for AuthInterceptor single-flight 401 refresh lock, expiry signal, PhotoPickerService defaults & hydration window
import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/core/network/api_endpoints.dart';
import 'package:vigorai_app/core/network/dio_client.dart';
import 'package:vigorai_app/core/platform/photo_picker_service.dart';
import 'package:vigorai_app/core/platform/workmanager_reminder_service.dart';

class _MemorySecureStorage extends FlutterSecureStorage {
  final Map<String, String> store = {};
  _MemorySecureStorage() : super();

  @override
  Future<String?> read({
    required String key,
    IOSOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    MacOsOptions? mOptions,
    WindowsOptions? wOptions,
  }) async =>
      store[key];

  @override
  Future<void> write({
    required String key,
    required String? value,
    IOSOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    MacOsOptions? mOptions,
    WindowsOptions? wOptions,
  }) async {
    if (value == null) {
      store.remove(key);
    } else {
      store[key] = value;
    }
  }

  @override
  Future<void> delete({
    required String key,
    IOSOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    MacOsOptions? mOptions,
    WindowsOptions? wOptions,
  }) async {
    store.remove(key);
  }
}

class _FakeHttpAdapter implements HttpClientAdapter {
  final Future<ResponseBody> Function(RequestOptions options) handler;

  _FakeHttpAdapter(this.handler);

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) {
    return handler(options);
  }

  @override
  void close({bool force = false}) {}
}

ResponseBody _jsonResponse(int statusCode, Map<String, dynamic> body) {
  return ResponseBody.fromString(
    jsonEncode(body),
    statusCode,
    headers: {
      Headers.contentTypeHeader: ['application/json; charset=utf-8'],
    },
  );
}

void main() {
  group('AuthInterceptor 401 single-flight refresh & session expiry', () {
    test(
      '2 concurrent 401s trigger exactly 1 /refresh call and both retries succeed',
      () async {
        final storage = _MemorySecureStorage()
          ..store[StorageKeys.accessToken] = 'expired-access'
          ..store[StorageKeys.refreshToken] = 'valid-refresh';

        var refreshCalls = 0;
        final refreshStarted = Completer<void>();
        final refreshGate = Completer<void>();

        final baseOptions = BaseOptions(baseUrl: 'https://api.test.local');
        final refreshDio = Dio(baseOptions)
          ..httpClientAdapter = _FakeHttpAdapter((options) async {
            if (options.path == ApiEndpoints.refresh) {
              refreshCalls++;
              if (!refreshStarted.isCompleted) refreshStarted.complete();
              await refreshGate.future;
              return _jsonResponse(200, {
                'access_token': 'fresh-access-123',
                'refresh_token': 'fresh-refresh-456',
              });
            }
            return _jsonResponse(404, {'detail': 'not found'});
          });

        final dio = Dio(baseOptions)
          ..httpClientAdapter = _FakeHttpAdapter((options) async {
            final auth = options.headers['Authorization'];
            if (auth == 'Bearer fresh-access-123') {
              return _jsonResponse(200, {'ok': true, 'path': options.path});
            }
            return _jsonResponse(401, {'detail': 'token expired'});
          });

        var expiredCallbacks = 0;
        dio.interceptors.add(
          AuthInterceptor(
            storage,
            refreshDio,
            dio,
            onSessionExpired: () => expiredCallbacks++,
          ),
        );

        final f1 = dio.get<Map<String, dynamic>>('/api/v1/health/biometrics');
        final f2 = dio.get<Map<String, dynamic>>('/api/v1/health/meals');

        // Wait deterministically for /refresh to start and let both 401s park on _refreshInFlight
        await refreshStarted.future;
        await Future<void>.delayed(const Duration(milliseconds: 20));
        expect(refreshCalls, 1);

        refreshGate.complete();
        final results = await Future.wait([f1, f2]);

        expect(refreshCalls, 1);
        expect(expiredCallbacks, 0);
        expect(results[0].statusCode, 200);
        expect(results[1].statusCode, 200);
        expect(results[0].data?['path'], '/api/v1/health/biometrics');
        expect(results[1].data?['path'], '/api/v1/health/meals');
        expect(storage.store[StorageKeys.accessToken], 'fresh-access-123');
        expect(storage.store[StorageKeys.refreshToken], 'fresh-refresh-456');
      },
    );

    test(
      'failed refresh clears stored tokens and invokes onSessionExpired once',
      () async {
        final storage = _MemorySecureStorage()
          ..store[StorageKeys.accessToken] = 'expired-access'
          ..store[StorageKeys.refreshToken] = 'revoked-refresh'
          ..store[StorageKeys.currentUserJson] = '{"id":"u1"}';

        var refreshCalls = 0;
        final baseOptions = BaseOptions(baseUrl: 'https://api.test.local');
        final refreshDio = Dio(baseOptions)
          ..httpClientAdapter = _FakeHttpAdapter((options) async {
            if (options.path == ApiEndpoints.refresh) {
              refreshCalls++;
              return _jsonResponse(401, {'detail': 'refresh revoked'});
            }
            return _jsonResponse(404, {'detail': 'not found'});
          });

        final dio = Dio(baseOptions)
          ..httpClientAdapter = _FakeHttpAdapter((options) async {
            return _jsonResponse(401, {'detail': 'token expired'});
          });

        var expiredCallbacks = 0;
        dio.interceptors.add(
          AuthInterceptor(
            storage,
            refreshDio,
            dio,
            onSessionExpired: () => expiredCallbacks++,
          ),
        );

        await expectLater(
          Future.wait([
            dio.get<Map<String, dynamic>>('/api/v1/health/biometrics'),
            dio.get<Map<String, dynamic>>('/api/v1/health/meals'),
          ]),
          throwsA(isA<DioException>()),
        );

        expect(refreshCalls, 1);
        expect(expiredCallbacks, 1);
        expect(storage.store.containsKey(StorageKeys.accessToken), isFalse);
        expect(storage.store.containsKey(StorageKeys.refreshToken), isFalse);
        expect(storage.store.containsKey(StorageKeys.currentUserJson), isFalse);
      },
    );

    test('authSessionExpiredCounterProvider starts at 0 and can increment', () {
      final container = ProviderContainer();
      addTearDown(container.dispose);

      expect(container.read(authSessionExpiredCounterProvider), 0);
      container.read(authSessionExpiredCounterProvider.notifier).state++;
      expect(container.read(authSessionExpiredCounterProvider), 1);
    });
  });

  group('WorkmanagerReminderService & PhotoPickerService contracts', () {
    test('isWithinHydrationWindow enforces 07:00..21:30 boundaries', () {
      expect(
        WorkmanagerReminderService.isWithinHydrationWindow(
          DateTime(2026, 12, 9, 0, 0),
        ),
        isFalse,
      );
      expect(
        WorkmanagerReminderService.isWithinHydrationWindow(
          DateTime(2026, 12, 9, 6, 59),
        ),
        isFalse,
      );
      expect(
        WorkmanagerReminderService.isWithinHydrationWindow(
          DateTime(2026, 12, 9, 7, 0),
        ),
        isTrue,
      );
      expect(
        WorkmanagerReminderService.isWithinHydrationWindow(
          DateTime(2026, 12, 9, 14, 15),
        ),
        isTrue,
      );
      expect(
        WorkmanagerReminderService.isWithinHydrationWindow(
          DateTime(2026, 12, 9, 21, 30),
        ),
        isTrue,
      );
      expect(
        WorkmanagerReminderService.isWithinHydrationWindow(
          DateTime(2026, 12, 9, 21, 31),
        ),
        isFalse,
      );
      expect(
        WorkmanagerReminderService.isWithinHydrationWindow(
          DateTime(2026, 12, 9, 23, 59),
        ),
        isFalse,
      );
    });

    test('PhotoPickerService uses tightened 960x960 @ 78% defaults', () {
      expect(PhotoPickerService.defaultMaxDimension, 960);
      expect(PhotoPickerService.defaultImageQuality, 78);
      expect(PhotoPickerService.maxAllowedBytes, 300 * 1024);
    });

    test('WorkmanagerReminderService.requestNotificationPermission invokes channel on Android and falls back cleanly', () async {
      TestWidgetsFlutterBinding.ensureInitialized();
      debugDefaultTargetPlatformOverride = TargetPlatform.android;
      addTearDown(() {
        debugDefaultTargetPlatformOverride = null;
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(
          const MethodChannel('com.vigorai.app/health_reminders'),
          null,
        );
      });

      final calls = <String>[];
      var mockGranted = true;
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(
        const MethodChannel('com.vigorai.app/health_reminders'),
        (call) async {
          calls.add(call.method);
          if (call.method == 'requestNotificationPermission') {
            return mockGranted;
          }
          return true;
        },
      );

      final service = WorkmanagerReminderService();
      expect(await service.requestNotificationPermission(), isTrue);
      expect(calls, contains('requestNotificationPermission'));

      mockGranted = false;
      expect(await service.requestNotificationPermission(), isFalse);

      // MissingPluginException fallback
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(
        const MethodChannel('com.vigorai.app/health_reminders'),
        null,
      );
      expect(await service.requestNotificationPermission(), isTrue);
    });
  });
}
