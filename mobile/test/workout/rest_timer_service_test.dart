// [OWNER: M2] Unit & Widget Tests for Smart Rest Timer Service & LiveWorkoutLoggerScreen Rest Banner (T-M2-13)
import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/core/database/ai_cache_tables.drift.dart';
import 'package:vigorai_app/core/database/app_database.dart';
import 'package:vigorai_app/features/ai_analytics/data/ai_analytics_repository.dart';
import 'package:vigorai_app/features/gym3d/data/exercise_repository.dart';
import 'package:vigorai_app/features/workout/data/workout_repository.dart';
import 'package:vigorai_app/features/workout/presentation/live_workout_logger_screen.dart';
import 'package:vigorai_app/features/workout/timer/rest_timer_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('RestTimerService (Dart fallback mode)', () {
    test('start, +15s, -15s, clamp 0..600, and skip', () async {
      var fakeNow = DateTime.utc(2026, 12, 23, 10, 0, 0);
      final service = RestTimerService(
        useNativeOverride: false,
        nowProvider: () => fakeNow,
      );
      addTearDown(service.dispose);

      final events = <RestTimerSnapshot>[];
      final sub = service.stateStream.listen(events.add);
      addTearDown(sub.cancel);

      // Start clamps upper bound to 600s
      await service.start(999);
      expect(service.isRunning, isTrue);
      expect(service.remainingSeconds, 600);

      // +15s clamps at 600s
      await service.adjust(15);
      expect(service.remainingSeconds, 600);

      // -15s lowers to 585s
      await service.adjust(-15);
      expect(service.remainingSeconds, 585);

      // -1000s clamps to 0 and stops without natural completion flag
      await service.adjust(-1000);
      expect(service.isRunning, isFalse);
      expect(service.remainingSeconds, 0);
      expect(service.current.completed, isFalse);

      // Start negative/zero skips cleanly
      await service.start(0);
      expect(service.isRunning, isFalse);
      expect(service.remainingSeconds, 0);

      // Start 90s then explicit skip()
      await service.start(90);
      expect(service.isRunning, isTrue);
      expect(service.remainingSeconds, 90);
      await service.skip();
      expect(service.isRunning, isFalse);
      expect(service.remainingSeconds, 0);
      expect(service.current.completed, isFalse);
      expect(events, isNotEmpty);
    });

    test('fires completed=true when countdown reaches 00:00 naturally', () async {
      var fakeNow = DateTime.utc(2026, 12, 23, 10, 0, 0);
      final service = RestTimerService(
        useNativeOverride: false,
        nowProvider: () => fakeNow,
      );
      addTearDown(service.dispose);

      final events = <RestTimerSnapshot>[];
      final sub = service.stateStream.listen(events.add);
      addTearDown(sub.cancel);

      await service.start(3);
      expect(service.remainingSeconds, 3);

      // Simulate screen lock / Doze advancing wall clock past end time
      fakeNow = fakeNow.add(const Duration(seconds: 4));
      final synced = await service.syncFromNative();
      expect(synced.isRunning, isFalse);
      expect(synced.remainingSeconds, 0);
      expect(synced.completed, isTrue);
      expect(events.last.completed, isTrue);
    });
  });

  group('RestTimerService (Mocked Android MethodChannel)', () {
    const channelName = 'com.vigorai.app/rest_timer_test';
    const eventsChannelName = 'com.vigorai.app/rest_timer_events_test';
    const methodChannel = MethodChannel(channelName);
    const eventChannel = EventChannel(eventsChannelName);

    final recordedCalls = <MethodCall>[];
    var mockRemaining = 0;
    var mockRunning = false;

    setUp(() {
      recordedCalls.clear();
      mockRemaining = 0;
      mockRunning = false;
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(methodChannel, (call) async {
        recordedCalls.add(call);
        switch (call.method) {
          case 'start':
            final sec = (call.arguments as Map)['seconds'] as int;
            mockRemaining = sec.clamp(0, 600);
            mockRunning = mockRemaining > 0;
            return true;
          case 'adjust':
            final delta = (call.arguments as Map)['delta'] as int;
            mockRemaining = (mockRemaining + delta).clamp(0, 600);
            mockRunning = mockRemaining > 0;
            return true;
          case 'skip':
            mockRemaining = 0;
            mockRunning = false;
            return true;
          case 'getRemaining':
            return <String, dynamic>{
              'remaining_seconds': mockRemaining,
              'is_running': mockRunning,
            };
          default:
            return null;
        }
      });
    });

    tearDown(() {
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(methodChannel, null);
    });

    test('invokes start, adjust, getRemaining, and skip with clamped values', () async {
      final service = RestTimerService(
        methodChannel: methodChannel,
        eventChannel: eventChannel,
        useNativeOverride: true,
      );
      addTearDown(service.dispose);

      await service.start(750);
      expect(recordedCalls.last.method, 'start');
      expect((recordedCalls.last.arguments as Map)['seconds'], 600);
      expect(service.remainingSeconds, 600);
      expect(service.isRunning, isTrue);

      await service.adjust(-15);
      expect(recordedCalls.last.method, 'adjust');
      expect((recordedCalls.last.arguments as Map)['delta'], -15);
      expect(service.remainingSeconds, 585);

      await service.adjust(15);
      expect(recordedCalls.last.method, 'adjust');
      expect((recordedCalls.last.arguments as Map)['delta'], 15);
      expect(service.remainingSeconds, 600);

      // Simulate native service ticking in background while screen locked
      mockRemaining = 42;
      mockRunning = true;
      final synced = await service.syncFromNative();
      expect(recordedCalls.last.method, 'getRemaining');
      expect(synced.remainingSeconds, 42);
      expect(synced.isRunning, isTrue);

      await service.skip();
      expect(recordedCalls.last.method, 'skip');
      expect(service.isRunning, isFalse);
      expect(service.remainingSeconds, 0);
    });

    test('falls back seamlessly to Dart timer on MissingPluginException', () async {
      const missingChannel = MethodChannel('com.vigorai.app/rest_timer_missing');
      const missingEvents = EventChannel('com.vigorai.app/rest_timer_events_missing');
      final service = RestTimerService(
        methodChannel: missingChannel,
        eventChannel: missingEvents,
        useNativeOverride: true,
      );
      addTearDown(service.dispose);

      await service.start(60);
      expect(service.isRunning, isTrue);
      expect(service.remainingSeconds, 60);

      await service.adjust(15);
      expect(service.remainingSeconds, 75);

      await service.skip();
      expect(service.isRunning, isFalse);
      expect(service.remainingSeconds, 0);
    });

    test('requestPermissions parses granted, partial denial, and MissingPluginException', () async {
      const permChannel = MethodChannel('com.vigorai.app/rest_timer_perm_test');
      const permEvents = EventChannel('com.vigorai.app/rest_timer_events_perm_test');
      Map<String, dynamic> mockResponse = {
        'notifications': true,
        'activity_recognition': true,
      };
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(permChannel, (call) async {
        if (call.method == 'requestTimerPermissions') return mockResponse;
        return null;
      });
      addTearDown(() {
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(permChannel, null);
      });

      final service = RestTimerService(
        methodChannel: permChannel,
        eventChannel: permEvents,
        useNativeOverride: true,
      );
      addTearDown(service.dispose);

      final allOk = await service.requestPermissions();
      expect(allOk.allGranted, isTrue);
      expect(allOk.notificationsGranted, isTrue);
      expect(allOk.activityRecognitionGranted, isTrue);

      mockResponse = {
        'notifications': true,
        'activity_recognition': false,
      };
      final partial = await service.requestPermissions();
      expect(partial.allGranted, isFalse);
      expect(partial.notificationsGranted, isTrue);
      expect(partial.activityRecognitionGranted, isFalse);

      final missingService = RestTimerService(
        methodChannel: const MethodChannel('com.vigorai.app/rest_timer_perm_missing'),
        eventChannel: const EventChannel('com.vigorai.app/rest_timer_events_perm_missing'),
        useNativeOverride: true,
      );
      addTearDown(missingService.dispose);
      final fallback = await missingService.requestPermissions();
      expect(fallback.allGranted, isTrue);
    });
  });

  group('LiveWorkoutLoggerScreen — Rest Timer Banner', () {
    testWidgets(
      'shows rest banner on completing a working set and supports -15s / +15s / Bỏ qua',
      (tester) async {
        tester.view.physicalSize = const Size(800, 1400);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);

        final db = AppDatabase.forTesting(NativeDatabase.memory());
        addTearDown(db.close);
        final dio = Dio();
        final exRepo = ExerciseRepository(db, dio, useMockApi: true);
        final workoutRepo = WorkoutRepository(db, dio, exRepo);

        final timerService = RestTimerService(useNativeOverride: false);
        addTearDown(timerService.dispose);

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              exerciseRepositoryProvider.overrideWithValue(exRepo),
              workoutRepositoryProvider.overrideWithValue(workoutRepo),
              aiReadinessProvider.overrideWith(
                (ref) async => const AiReadinessSnapshotModel(
                  targetDateIso: '2026-12-23',
                  modelVersion: 'test-model',
                  readinessScore: 80.0,
                  readinessLevel: 'READY',
                  weightRecommendations: [],
                  disclaimer: 'Test disclaimer',
                ),
              ),
              restTimerServiceProvider.overrideWithValue(timerService),
            ],
            child: const MaterialApp(
              home: LiveWorkoutLoggerScreen(
                initialExerciseCode: 'BARBELL_BENCH_PRESS',
              ),
            ),
          ),
        );

        // Wait for _initWorkout() to finish loading
        await tester.pump();
        for (var i = 0;
            i < 40 && find.byTooltip('Hoàn thành hiệp').evaluate().isEmpty;
            i++) {
          await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 50)),
          );
          await tester.pump();
        }
        await tester.pump(const Duration(milliseconds: 50));

        // Tick first working set -> Barbell default rest is 150s (02:30)
        await tester.tap(find.byTooltip('Hoàn thành hiệp').first);
        for (var i = 0; i < 20 && find.text('Bỏ qua').evaluate().isEmpty; i++) {
          await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 30)),
          );
          await tester.pump();
        }
        await tester.pump();

        expect(find.text('Nghỉ giữa hiệp: 02:30'), findsOneWidget);
        expect(find.text('-15s'), findsOneWidget);
        expect(find.text('+15s'), findsOneWidget);
        expect(find.text('Bỏ qua'), findsOneWidget);

        // Tap -15s -> 02:15
        await tester.tap(find.text('-15s'));
        await tester.pump();
        expect(find.text('Nghỉ giữa hiệp: 02:15'), findsOneWidget);

        // Tap +15s -> 02:30
        await tester.tap(find.text('+15s'));
        await tester.pump();
        expect(find.text('Nghỉ giữa hiệp: 02:30'), findsOneWidget);

        // Tap Bỏ qua -> banner disappears
        await tester.tap(find.text('Bỏ qua'));
        await tester.pump();
        expect(find.text('Bỏ qua'), findsNothing);
        expect(timerService.isRunning, isFalse);
      },
    );
  });
}
