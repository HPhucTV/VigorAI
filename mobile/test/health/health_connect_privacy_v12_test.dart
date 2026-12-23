// [OWNER: M1] Unit & Widget Tests cho Health Connect Bridge, Merge Logic, StepsScreen & PrivacyCenterScreen (T-M1-13, T-M1-14)
import 'dart:io';

import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:health/health.dart';
import 'package:vigorai_app/core/database/app_database.dart';
import 'package:vigorai_app/core/database/health_tables.drift.dart';
import 'package:vigorai_app/core/platform/health_connect_bridge.dart';
import 'package:vigorai_app/core/platform/workmanager_reminder_service.dart';
import 'package:vigorai_app/core/sync/sync_queue_manager.dart';
import 'package:vigorai_app/core/theme/app_theme.dart';
import 'package:vigorai_app/features/ai_analytics/data/ai_analytics_repository.dart';
import 'package:vigorai_app/features/auth_privacy/data/auth_repository.dart';
import 'package:vigorai_app/features/auth_privacy/presentation/auth_controller.dart';
import 'package:vigorai_app/features/auth_privacy/privacy_center/privacy_center_screen.dart';
import 'package:vigorai_app/features/gym3d/data/asset_cache_manager.dart';
import 'package:vigorai_app/features/gym3d/data/exercise_repository.dart';
import 'package:vigorai_app/features/health/data/health_repository.dart';
import 'package:vigorai_app/features/health/presentation/health_dashboard_screen.dart';
import 'package:vigorai_app/features/health/steps/presentation/steps_screen.dart';
import 'package:vigorai_app/features/workout/data/workout_repository.dart';

class _InMemoryPreferenceStore implements HealthPreferenceStore {
  final Map<String, String> values = {};

  @override
  Future<String?> read(String key) async => values[key];

  @override
  Future<void> write(String key, String value) async {
    values[key] = value;
  }
}

class _MockHealthPluginAdapter implements HealthPluginAdapter {
  HealthConnectSdkStatus? sdkStatus = HealthConnectSdkStatus.sdkAvailable;
  bool? hasPermResult = false;
  bool requestAuthResult = true;
  bool throwOnRevoke = false;
  bool configured = false;
  bool revokeCalled = false;
  List<HealthDataType>? lastRequestedTypes;
  List<HealthDataAccess>? lastRequestedPermissions;

  final Map<String, int> stepsByDateIso = {};
  List<HealthDataPoint> dataPoints = [];

  @override
  Future<void> configure() async {
    configured = true;
  }

  @override
  Future<HealthConnectSdkStatus?> getHealthConnectSdkStatus() async => sdkStatus;

  @override
  Future<bool?> hasPermissions(
    List<HealthDataType> types, {
    List<HealthDataAccess>? permissions,
  }) async =>
      hasPermResult;

  @override
  Future<bool> requestAuthorization(
    List<HealthDataType> types, {
    List<HealthDataAccess>? permissions,
  }) async {
    lastRequestedTypes = List<HealthDataType>.from(types);
    lastRequestedPermissions =
        permissions != null ? List<HealthDataAccess>.from(permissions) : null;
    return requestAuthResult;
  }

  @override
  Future<void> revokePermissions() async {
    revokeCalled = true;
    if (throwOnRevoke) {
      throw UnsupportedError('Revoke not supported on test device');
    }
  }

  @override
  Future<int?> getTotalStepsInInterval(
    DateTime startTime,
    DateTime endTime, {
    bool includeManualEntry = true,
  }) async {
    final iso = HealthConnectBridge.formatDateIso(startTime);
    return stepsByDateIso[iso];
  }

  @override
  Future<List<HealthDataPoint>> getHealthDataFromTypes({
    required List<HealthDataType> types,
    required DateTime startTime,
    required DateTime endTime,
  }) async {
    return dataPoints.where((pt) => types.contains(pt.type)).toList();
  }

  @override
  Future<void> installHealthConnect() async {}
}

class _StubAuthRepository implements AuthRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => null;
}

class _FakeAuthController extends AuthController {
  _FakeAuthController(AuthState initial) : super(_StubAuthRepository()) {
    state = initial;
  }

  @override
  Future<void> restoreSession() async {}
}

class _StubHealthRepository implements HealthRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => null;
}

class _StubSyncQueueManager implements SyncQueueManager {
  @override
  dynamic noSuchMethod(Invocation invocation) => null;

  @override
  Future<int> countPendingChanges() async => 0;
}

class _FakeHealthDashboardController extends HealthDashboardController {
  bool connectCalled = false;
  bool disconnectCalled = false;
  bool syncCalled = false;

  _FakeHealthDashboardController(
    HealthDashboardState initial, {
    AuthUserProfile? user,
  }) : super(
          _StubHealthRepository(),
          _StubSyncQueueManager(),
          WorkmanagerReminderService(),
          user,
        ) {
    state = initial;
  }

  @override
  Future<void> load({
    String? activityLevelOverride,
    String? fitnessGoalOverride,
  }) async {}

  @override
  Future<bool> connectHealthConnect() async {
    connectCalled = true;
    state = state.copyWith(
      healthConnectConnected: true,
      healthConnectStatusLabel: 'Đã kết nối Health Connect',
      stepsDataSourceLabel: 'Health Connect',
    );
    return true;
  }

  @override
  Future<void> disconnectHealthConnect() async {
    disconnectCalled = true;
    state = state.copyWith(
      healthConnectConnected: false,
      healthConnectStatusLabel: 'Đã ngắt kết nối',
    );
  }

  @override
  Future<bool> syncHealthConnect() async {
    syncCalled = true;
    state = state.copyWith(
      healthConnectConnected: true,
      healthConnectStatusLabel: 'Đã kết nối Health Connect',
      stepsDataSourceLabel: 'Health Connect',
    );
    return true;
  }
}

class _FakeAssetCacheManager extends AssetCacheManager {
  int bytes;
  bool cleared = false;

  _FakeAssetCacheManager(this.bytes)
      : super(cacheDirectoryResolver: () async => Directory.systemTemp);

  @override
  Future<int> getCacheSizeBytes() async => bytes;

  @override
  Future<void> clearAllCachedAssets() async {
    cleared = true;
    bytes = 0;
  }
}

HealthDataPoint _numericPoint({
  required HealthDataType type,
  required num value,
  required DateTime from,
  required DateTime to,
  HealthDataUnit unit = HealthDataUnit.KILOCALORIE,
}) {
  return HealthDataPoint(
    uuid: 'pt-${type.name}-${from.millisecondsSinceEpoch}',
    value: NumericHealthValue(numericValue: value),
    type: type,
    unit: unit,
    dateFrom: from,
    dateTo: to,
    sourcePlatform: HealthPlatformType.googleHealthConnect,
    sourceDeviceId: 'dev-1',
    sourceId: 'com.google.android.apps.fitness',
    sourceName: 'Google Fit',
  );
}

HealthDashboardState _sampleState({
  bool hcConnected = false,
  String hcStatus = 'Chưa kết nối',
  String stepsSource = 'Nhập tay',
}) {
  final now = DateTime(2026, 12, 23, 10, 0);
  final todayIso = HealthConnectBridge.formatDateIso(now);
  final history = [
    for (var i = 6; i >= 0; i--)
      DailyHealthModel(
        id: 'd-$i',
        logDateIso: HealthConnectBridge.formatDateIso(
          now.subtract(Duration(days: i)),
        ),
        stepsCount: 4000 + (6 - i) * 700,
        targetSteps: 8000,
        distanceKm: 3.1 + (6 - i) * 0.5,
        activeCaloriesKcal: 210 + (6 - i) * 25,
        sleepHours: 7.2,
        updatedAt: now.toUtc(),
      ),
  ];

  return HealthDashboardState(
    isLoading: false,
    dailyHealth: history.last.copyWith(
      stepsCount: 8200,
      distanceKm: 5.85,
      activeCaloriesKcal: 340,
      sleepHours: 7.5,
    ),
    stepsHistory7Days: history,
    sleepHistory7Days: history,
    healthConnectConnected: hcConnected,
    healthConnectStatusLabel: hcStatus,
    stepsDataSourceLabel: stepsSource,
    sleepDataSourceLabel: stepsSource,
    biometrics: [
      BiometricLogModel(
        id: 'bio-1',
        weightKg: 70.0,
        bmi: 23.6,
        loggedDateIso: todayIso,
        updatedAt: now.toUtc(),
      ),
    ],
  );
}

Future<void> _pumpNarrow(
  WidgetTester tester, {
  required Widget home,
  required _FakeHealthDashboardController healthController,
  List<Override> extraOverrides = const [],
  ThemeData? theme,
}) async {
  tester.view.devicePixelRatio = 1.0;
  tester.view.physicalSize = const Size(360, 800);
  addTearDown(() {
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
  });

  const auth = AuthState(
    isInitialized: true,
    disclaimerAccepted: true,
    isAuthenticated: true,
    user: AuthUserProfile(
      id: 'u-1',
      email: 'v12@vigorai.app',
      fullName: 'Trần Minh Quân',
      heightCm: 175.0,
    ),
  );

  await tester.pumpWidget(
    ProviderScope(
      key: UniqueKey(),
      overrides: [
        authControllerProvider.overrideWith((_) => _FakeAuthController(auth)),
        healthDashboardProvider.overrideWith((_) => healthController),
        ...extraOverrides,
      ],
      child: MaterialApp(
        theme: theme ?? AppTheme.lightTheme,
        darkTheme: AppTheme.darkTheme,
        builder: (context, child) {
          final mq = MediaQuery.of(context);
          return MediaQuery(
            data: mq.copyWith(textScaler: const TextScaler.linear(1.3)),
            child: child!,
          );
        },
        home: home,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  group('HealthConnectBridge (mock adapter)', () {
    test('maps SDK availability statuses properly', () async {
      final adapter = _MockHealthPluginAdapter();
      final prefs = _InMemoryPreferenceStore();
      final bridge = HealthConnectBridge(
        adapter: adapter,
        preferenceStore: prefs,
        isAndroidOverride: true,
      );

      adapter.sdkStatus = HealthConnectSdkStatus.sdkAvailable;
      expect(
        await bridge.getAvailabilityStatus(),
        HealthConnectAvailabilityStatus.available,
      );

      adapter.sdkStatus =
          HealthConnectSdkStatus.sdkUnavailableProviderUpdateRequired;
      expect(
        await bridge.getAvailabilityStatus(),
        HealthConnectAvailabilityStatus.updateRequired,
      );

      adapter.sdkStatus = HealthConnectSdkStatus.sdkUnavailable;
      expect(
        await bridge.getAvailabilityStatus(),
        HealthConnectAvailabilityStatus.unavailable,
      );

      final iosBridge = HealthConnectBridge(
        adapter: adapter,
        preferenceStore: prefs,
        isAndroidOverride: false,
      );
      expect(
        await iosBridge.getAvailabilityStatus(),
        HealthConnectAvailabilityStatus.unsupportedPlatform,
      );
    });

    test('requests READ access ONLY for Steps, Sleep, and Active Calories',
        () async {
      final adapter = _MockHealthPluginAdapter();
      final prefs = _InMemoryPreferenceStore();
      final bridge = HealthConnectBridge(
        adapter: adapter,
        preferenceStore: prefs,
        isAndroidOverride: true,
      );

      final granted = await bridge.requestHealthPermissionsWithRationale();
      expect(granted, isTrue);
      expect(adapter.configured, isTrue);
      expect(
        adapter.lastRequestedTypes,
        equals(const [
          HealthDataType.STEPS,
          HealthDataType.SLEEP_ASLEEP,
          HealthDataType.SLEEP_SESSION,
          HealthDataType.ACTIVE_ENERGY_BURNED,
        ]),
      );
      expect(
        adapter.lastRequestedPermissions,
        equals(const [
          HealthDataAccess.READ,
          HealthDataAccess.READ,
          HealthDataAccess.READ,
          HealthDataAccess.READ,
        ]),
      );
      expect(await bridge.isConnectedPreference(), isTrue);
    });

    test('fetchTodaySnapshot computes fallback distance, merges sleep intervals & sums active calories',
        () async {
      final now = DateTime(2026, 12, 23, 14, 0);
      final todayIso = HealthConnectBridge.formatDateIso(now);
      final adapter = _MockHealthPluginAdapter()
        ..stepsByDateIso[todayIso] = 10000
        ..dataPoints = [
          _numericPoint(
            type: HealthDataType.ACTIVE_ENERGY_BURNED,
            value: 180,
            from: DateTime(2026, 12, 23, 8, 0),
            to: DateTime(2026, 12, 23, 9, 0),
          ),
          _numericPoint(
            type: HealthDataType.ACTIVE_ENERGY_BURNED,
            value: 145,
            from: DateTime(2026, 12, 23, 11, 0),
            to: DateTime(2026, 12, 23, 12, 0),
          ),
          // Overlapping sleep intervals: 23:00-03:00 and 02:00-06:30 => 7.5h total (not 8.5h!)
          _numericPoint(
            type: HealthDataType.SLEEP_ASLEEP,
            value: 0,
            unit: HealthDataUnit.MINUTE,
            from: DateTime(2026, 12, 22, 23, 0),
            to: DateTime(2026, 12, 23, 3, 0),
          ),
          _numericPoint(
            type: HealthDataType.SLEEP_ASLEEP,
            value: 0,
            unit: HealthDataUnit.MINUTE,
            from: DateTime(2026, 12, 23, 2, 0),
            to: DateTime(2026, 12, 23, 6, 30),
          ),
          // Overlapping SLEEP_SESSION should NOT be added on top of SLEEP_ASLEEP
          _numericPoint(
            type: HealthDataType.SLEEP_SESSION,
            value: 450,
            unit: HealthDataUnit.MINUTE,
            from: DateTime(2026, 12, 22, 23, 0),
            to: DateTime(2026, 12, 23, 6, 30),
          ),
        ];

      final bridge = HealthConnectBridge(
        adapter: adapter,
        preferenceStore: _InMemoryPreferenceStore(),
        isAndroidOverride: true,
        nowProvider: () => now,
      );

      final snap = await bridge.fetchTodaySnapshot(heightCm: 172.0);
      expect(snap.logDateIso, todayIso);
      expect(snap.stepsCount, 10000);
      // 10000 * (172 * 0.415 / 100) / 1000 = 7.138 -> 7.14 km
      expect(snap.distanceKm, 7.14);
      expect(snap.activeCaloriesKcal, 325);
      expect(snap.sleepHours, 7.5);
      expect(snap.source, HealthConnectBridge.sourceHealthConnect);
    });

    test('fetchLast7DaysSnapshots returns 7 ascending days & disconnect handles errors safely',
        () async {
      final now = DateTime(2026, 12, 23, 12, 0);
      final adapter = _MockHealthPluginAdapter()..throwOnRevoke = true;
      final prefs = _InMemoryPreferenceStore();
      final bridge = HealthConnectBridge(
        adapter: adapter,
        preferenceStore: prefs,
        isAndroidOverride: true,
        nowProvider: () => now,
      );

      final week = await bridge.fetchLast7DaysSnapshots();
      expect(week.length, 7);
      expect(week.first.logDateIso, '2026-12-17');
      expect(week.last.logDateIso, '2026-12-23');

      await bridge.setConnectedPreference(true);
      await bridge.disconnect();
      expect(adapter.revokeCalled, isTrue);
      expect(await bridge.isConnectedPreference(), isFalse);

      // targetSteps clamping (3000..20000)
      expect(await bridge.getTargetSteps(), 8000);
      await bridge.setTargetSteps(1500);
      expect(await bridge.getTargetSteps(), 3000);
      await bridge.setTargetSteps(30000);
      expect(await bridge.getTargetSteps(), 20000);
    });
  });

  group('HealthRepository Health Connect merge logic (SQLite)', () {
    late AppDatabase db;
    late Directory tempDir;
    late _MockHealthPluginAdapter adapter;
    late _InMemoryPreferenceStore prefs;
    late HealthConnectBridge bridge;
    late HealthRepository repo;

    setUp(() async {
      db = AppDatabase.forTesting(NativeDatabase.memory());
      tempDir = await Directory.systemTemp.createTemp('vigorai_hc_merge_');
      adapter = _MockHealthPluginAdapter();
      prefs = _InMemoryPreferenceStore();
      final now = DateTime.now();
      bridge = HealthConnectBridge(
        adapter: adapter,
        preferenceStore: prefs,
        isAndroidOverride: true,
        nowProvider: () => now,
      );
      final intakeStore = SupplementIntakeStore(
        directoryResolver: () async => tempDir,
      );
      repo = HealthRepository(
        db,
        Dio(),
        intakeStore,
        _StubSyncQueueManager(),
        healthConnectBridge: bridge,
      );
    });

    tearDown(() async {
      await db.close();
      if (await tempDir.exists()) {
        await tempDir.delete(recursive: true);
      }
    });

    test('merges with max(localSteps, hcSteps) and preserves higher sleep value',
        () async {
      final today = DateTime.now();
      final todayIso = HealthRepository.todayIso(today);
      final yesterday = today.subtract(const Duration(days: 1));
      final yesterdayIso = HealthRepository.todayIso(yesterday);

      // Local manual entries
      await repo.saveStepsLog(
        stepsCount: 9500,
        activeCaloriesKcal: 400,
        logDate: today,
        heightCm: 175.0,
      );
      await repo.saveSleepLog(sleepHours: 8.0, qualityScore: 5, logDate: today);

      await repo.saveStepsLog(
        stepsCount: 3000,
        activeCaloriesKcal: 120,
        logDate: yesterday,
        heightCm: 175.0,
      );

      // Health Connect returns lower steps for today (6000) & higher steps for yesterday (7500)
      adapter.stepsByDateIso[todayIso] = 6000;
      adapter.stepsByDateIso[yesterdayIso] = 7500;
      adapter.dataPoints = [
        // Lower HC sleep for today (6.5h < local 8.0h -> keep 8.0h)
        _numericPoint(
          type: HealthDataType.SLEEP_ASLEEP,
          value: 0,
          unit: HealthDataUnit.MINUTE,
          from: DateTime(today.year, today.month, today.day, 0, 0),
          to: DateTime(today.year, today.month, today.day, 6, 30),
        ),
        // HC sleep for yesterday (7.0h > local 0.0h -> save 7.0h)
        _numericPoint(
          type: HealthDataType.SLEEP_ASLEEP,
          value: 0,
          unit: HealthDataUnit.MINUTE,
          from: DateTime(yesterday.year, yesterday.month, yesterday.day, 0, 0),
          to: DateTime(yesterday.year, yesterday.month, yesterday.day, 7, 0),
        ),
      ];

      final todayMerged = await repo.syncFromHealthConnect(
        heightCm: 175.0,
        referenceDate: today,
      );
      expect(todayMerged.stepsCount, 9500);
      expect(todayMerged.sleepHours, 8.0);
      expect(todayMerged.syncStatus, 'PENDING_UPDATE');

      final rows = await db.select(db.dailyHealthLogsTable).get();
      final yesterdayRow =
          rows.firstWhere((r) => r.logDateIso == yesterdayIso);
      expect(yesterdayRow.stepsCount, 7500);
      expect(yesterdayRow.sleepHours, 7.0);
      expect(yesterdayRow.syncStatus, 'PENDING_UPDATE');
      expect(
        await bridge.getStepsSourceForDate(yesterdayIso),
        HealthConnectBridge.sourceHealthConnect,
      );
      expect(
        await bridge.getSleepSourceForDate(yesterdayIso),
        HealthConnectBridge.sourceHealthConnect,
      );
      // Today stayed MANUAL because local 9500 > HC 6000
      expect(
        await bridge.getStepsSourceForDate(todayIso),
        HealthConnectBridge.sourceManual,
      );
    });
  });

  group('StepsScreen & PrivacyCenterScreen on 360dp + textScale 1.3x', () {
    testWidgets('StepsScreen renders progress, chart, rationale dialog & manual form cleanly',
        (tester) async {
      for (final theme in [AppTheme.lightTheme, AppTheme.darkTheme]) {
        final ctrl = _FakeHealthDashboardController(_sampleState());
        await _pumpNarrow(
          tester,
          home: StepsScreen(key: ValueKey('steps-${theme.brightness}')),
          healthController: ctrl,
          theme: theme,
        );

        expect(find.text('Bước chân & Vận động'), findsOneWidget);
        expect(find.text('8200'), findsOneWidget);
        expect(find.text('5.85 km'), findsOneWidget);
        expect(find.text('340 kcal'), findsOneWidget);
        expect(find.text('Nhập tay'), findsOneWidget);
        expect(find.text('Biểu đồ bước chân 7 ngày gần nhất'), findsOneWidget);

        // Tapping sync button opens Permission Rationale dialog before requesting access
        await tester.tap(find.byKey(const Key('steps_sync_hc_button')));
        await tester.pumpAndSettle();
        expect(find.text('Kết nối Android Health Connect'), findsOneWidget);
        expect(find.text('Tiếp tục cấp quyền'), findsOneWidget);
        await tester.tap(find.text('Tiếp tục cấp quyền'));
        await tester.pumpAndSettle();
        expect(ctrl.syncCalled, isTrue);
      }
    });

    testWidgets('PrivacyCenterScreen renders all required controls and medical disclaimer dialog',
        (tester) async {
      final cacheMgr = _FakeAssetCacheManager(3 * 1024 * 1024);
      final ctrl = _FakeHealthDashboardController(
        _sampleState(
          hcConnected: true,
          hcStatus: 'Đã kết nối Health Connect',
          stepsSource: 'Health Connect',
        ),
      );
      await _pumpNarrow(
        tester,
        home: const PrivacyCenterScreen(),
        healthController: ctrl,
        extraOverrides: [
          assetCacheManagerProvider.overrideWithValue(cacheMgr),
        ],
      );

      expect(find.text('Trung tâm Quyền riêng tư'), findsOneWidget);
      expect(find.text('Kết nối Android Health Connect'), findsOneWidget);
      expect(find.textContaining('3.00 MB'), findsOneWidget);
      expect(find.text('Xuất dữ liệu cá nhân (JSON)'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.byKey(const Key('privacy_policy_tile')),
        200,
      );
      expect(
        find.text(PrivacyCenterScreen.privacyPolicyUrl),
        findsOneWidget,
      );

      // Scroll to delete button and ensure zero overflow
      await tester.scrollUntilVisible(
        find.byKey(const Key('privacy_delete_account_button')),
        200,
      );
      expect(find.text('Xóa vĩnh viễn tài khoản'), findsOneWidget);

      // Open Medical Disclaimer dialog
      final disclaimerTile = find.byKey(const Key('privacy_disclaimer_tile'));
      await tester.scrollUntilVisible(disclaimerTile, -200);
      await tester.ensureVisible(disclaimerTile);
      await tester.pumpAndSettle();
      await tester.tap(disclaimerTile);
      await tester.pumpAndSettle();
      expect(find.text('Miễn trừ Trách nhiệm Y tế'), findsOneWidget);
      expect(find.textContaining('Mifflin-St Jeor'), findsWidgets);
      expect(find.textContaining('Epley'), findsWidgets);
      expect(find.textContaining('WHO Asia-Pacific'), findsWidgets);
      await tester.tap(find.text('Đã hiểu'));
      await tester.pumpAndSettle();

      // Toggle off Health Connect calls disconnect
      final hcSwitch = find.byKey(const Key('privacy_hc_switch'));
      await tester.scrollUntilVisible(hcSwitch, -200);
      await tester.ensureVisible(hcSwitch);
      await tester.pumpAndSettle();
      await tester.tap(hcSwitch);
      await tester.pumpAndSettle();
      expect(ctrl.disconnectCalled, isTrue);
    });

    testWidgets('HealthDashboardScreen VẬN ĐỘNG tile routes to /health/steps',
        (tester) async {
      final ctrl = _FakeHealthDashboardController(_sampleState());
      final router = GoRouter(
        initialLocation: '/health',
        routes: [
          GoRoute(
            path: '/health',
            builder: (_, __) => const HealthDashboardScreen(),
          ),
          GoRoute(
            path: '/health/steps',
            builder: (_, __) => const Scaffold(body: Text('STEPS_ROUTE_TARGET')),
          ),
        ],
      );

      tester.view.devicePixelRatio = 1.0;
      tester.view.physicalSize = const Size(360, 800);
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            authControllerProvider.overrideWith(
              (_) => _FakeAuthController(
                const AuthState(
                  isInitialized: true,
                  disclaimerAccepted: true,
                  isAuthenticated: true,
                ),
              ),
            ),
            healthDashboardProvider.overrideWith((_) => ctrl),
            workoutRoutinesProvider.overrideWith((_) async => const []),
            exercisesListProvider.overrideWith((_) async => const []),
            aiReadinessProvider.overrideWith(
              (_) async => AiAnalyticsRepository.newUserFallbackSnapshot(),
            ),
          ],
          child: MaterialApp.router(
            theme: AppTheme.lightTheme,
            routerConfig: router,
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('VẬN ĐỘNG'));
      await tester.pumpAndSettle();
      expect(find.text('STEPS_ROUTE_TARGET'), findsOneWidget);
    });
  });
}
