// [OWNER: M1] Cau noi Android Health Connect API (F02, F05, T-M1-13)
import 'dart:convert';
import 'dart:io' show Platform;
import 'dart:math' as math;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:health/health.dart';

import '../network/dio_client.dart';

/// Snapshot du lieu van dong & giac ngu theo ngay tu Health Connect hoac nhap tay.
class DailyHealthSnapshot {
  final String logDateIso;
  final int stepsCount;
  final double distanceKm;
  final int activeCaloriesKcal;
  final double sleepHours;
  final String source; // 'HEALTH_CONNECT' | 'MANUAL'

  const DailyHealthSnapshot({
    this.logDateIso = '',
    required this.stepsCount,
    required this.distanceKm,
    required this.activeCaloriesKcal,
    required this.sleepHours,
    this.source = HealthConnectBridge.sourceHealthConnect,
  });

  /// Uoc tinh quang duong (km) tu so buoc va chieu cao theo buoc chan trung binh (heightCm * 0.415).
  static double estimateDistanceKm(int steps, {double heightCm = 172.0}) {
    if (steps <= 0) return 0.0;
    final safeHeight = heightCm > 0 ? heightCm : 172.0;
    final strideMeters = (safeHeight * 0.415) / 100.0;
    final km = (steps * strideMeters) / 1000.0;
    return (km * 100).round() / 100.0;
  }
}

enum HealthConnectAvailabilityStatus {
  available,
  unavailable,
  updateRequired,
  unsupportedPlatform;

  String get labelVi {
    switch (this) {
      case HealthConnectAvailabilityStatus.available:
        return 'Sẵn sàng trên thiết bị';
      case HealthConnectAvailabilityStatus.updateRequired:
        return 'Cần cập nhật Health Connect';
      case HealthConnectAvailabilityStatus.unavailable:
        return 'Chưa cài đặt Health Connect';
      case HealthConnectAvailabilityStatus.unsupportedPlatform:
        return 'Không hỗ trợ trên nền tảng này';
    }
  }
}

/// Giao dien boc package `health` de unit test co the mock sach se khong can platform channel.
abstract class HealthPluginAdapter {
  Future<void> configure();
  Future<HealthConnectSdkStatus?> getHealthConnectSdkStatus();
  Future<bool?> hasPermissions(
    List<HealthDataType> types, {
    List<HealthDataAccess>? permissions,
  });
  Future<bool> requestAuthorization(
    List<HealthDataType> types, {
    List<HealthDataAccess>? permissions,
  });
  Future<void> revokePermissions();
  Future<int?> getTotalStepsInInterval(
    DateTime startTime,
    DateTime endTime, {
    bool includeManualEntry = true,
  });
  Future<List<HealthDataPoint>> getHealthDataFromTypes({
    required List<HealthDataType> types,
    required DateTime startTime,
    required DateTime endTime,
  });
  Future<void> installHealthConnect();
}

class RealHealthPluginAdapter implements HealthPluginAdapter {
  final Health _health;
  bool _configured = false;

  RealHealthPluginAdapter({Health? health}) : _health = health ?? Health();

  @override
  Future<void> configure() async {
    if (_configured) return;
    await _health.configure();
    _configured = true;
  }

  @override
  Future<HealthConnectSdkStatus?> getHealthConnectSdkStatus() {
    return _health.getHealthConnectSdkStatus();
  }

  @override
  Future<bool?> hasPermissions(
    List<HealthDataType> types, {
    List<HealthDataAccess>? permissions,
  }) {
    return _health.hasPermissions(types, permissions: permissions);
  }

  @override
  Future<bool> requestAuthorization(
    List<HealthDataType> types, {
    List<HealthDataAccess>? permissions,
  }) {
    return _health.requestAuthorization(types, permissions: permissions);
  }

  @override
  Future<void> revokePermissions() {
    return _health.revokePermissions();
  }

  @override
  Future<int?> getTotalStepsInInterval(
    DateTime startTime,
    DateTime endTime, {
    bool includeManualEntry = true,
  }) {
    return _health.getTotalStepsInInterval(
      startTime,
      endTime,
      includeManualEntry: includeManualEntry,
    );
  }

  @override
  Future<List<HealthDataPoint>> getHealthDataFromTypes({
    required List<HealthDataType> types,
    required DateTime startTime,
    required DateTime endTime,
  }) {
    return _health.getHealthDataFromTypes(
      types: types,
      startTime: startTime,
      endTime: endTime,
    );
  }

  @override
  Future<void> installHealthConnect() {
    return _health.installHealthConnect();
  }
}

/// Giao dien luu tuy chon cuc bo (ket noi Health Connect, muc tieu buoc, nguon du lieu).
abstract class HealthPreferenceStore {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
}

class SecureHealthPreferenceStore implements HealthPreferenceStore {
  final FlutterSecureStorage _storage;

  SecureHealthPreferenceStore(this._storage);

  @override
  Future<String?> read(String key) async {
    try {
      return await _storage.read(key: key);
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> write(String key, String value) async {
    try {
      await _storage.write(key: key, value: value);
    } catch (_) {
      // An toan trong moi truong test khong co platform channel
    }
  }
}

class HealthConnectBridge {
  static const String sourceHealthConnect = 'HEALTH_CONNECT';
  static const String sourceManual = 'MANUAL';

  static const int minTargetSteps = 3000;
  static const int maxTargetSteps = 20000;
  static const int defaultTargetSteps = 8000;

  static const String prefConnectedKey = 'vigorai_hc_connected';
  static const String prefTargetStepsKey = 'vigorai_target_steps';
  static const String prefStepsSourceMapKey = 'vigorai_hc_steps_sources_json';
  static const String prefSleepSourceMapKey = 'vigorai_hc_sleep_sources_json';

  /// Chi xin quyen READ cho dung 3 nhom du lieu: Buoc chan, Giac ngu, Calo van dong.
  static const List<HealthDataType> readTypes = [
    HealthDataType.STEPS,
    HealthDataType.SLEEP_ASLEEP,
    HealthDataType.SLEEP_SESSION,
    HealthDataType.ACTIVE_ENERGY_BURNED,
  ];

  static const List<HealthDataAccess> readPermissions = [
    HealthDataAccess.READ,
    HealthDataAccess.READ,
    HealthDataAccess.READ,
    HealthDataAccess.READ,
  ];

  final HealthPluginAdapter _adapter;
  final HealthPreferenceStore _preferenceStore;
  final bool? _isAndroidOverride;
  final DateTime Function() _nowProvider;

  HealthConnectBridge({
    HealthPluginAdapter? adapter,
    HealthPreferenceStore? preferenceStore,
    bool? isAndroidOverride,
    DateTime Function()? nowProvider,
  })  : _adapter = adapter ?? RealHealthPluginAdapter(),
        _preferenceStore = preferenceStore ??
            SecureHealthPreferenceStore(
              const FlutterSecureStorage(
                aOptions: AndroidOptions(encryptedSharedPreferences: true),
              ),
            ),
        _isAndroidOverride = isAndroidOverride,
        _nowProvider = nowProvider ?? DateTime.now;

  bool get _isAndroid {
    if (_isAndroidOverride != null) return _isAndroidOverride;
    if (kIsWeb) return false;
    return Platform.isAndroid;
  }

  static String formatDateIso(DateTime dt) {
    final m = dt.month.toString().padLeft(2, '0');
    final d = dt.day.toString().padLeft(2, '0');
    return '${dt.year}-$m-$d';
  }

  Future<HealthConnectAvailabilityStatus> getAvailabilityStatus() async {
    if (!_isAndroid) {
      return HealthConnectAvailabilityStatus.unsupportedPlatform;
    }
    try {
      final status = await _adapter.getHealthConnectSdkStatus();
      switch (status) {
        case HealthConnectSdkStatus.sdkAvailable:
          return HealthConnectAvailabilityStatus.available;
        case HealthConnectSdkStatus.sdkUnavailableProviderUpdateRequired:
          return HealthConnectAvailabilityStatus.updateRequired;
        case HealthConnectSdkStatus.sdkUnavailable:
        case null:
          return HealthConnectAvailabilityStatus.unavailable;
      }
    } catch (_) {
      return HealthConnectAvailabilityStatus.unavailable;
    }
  }

  Future<bool> isConnectedPreference() async {
    final raw = await _preferenceStore.read(prefConnectedKey);
    return raw == 'true';
  }

  Future<void> setConnectedPreference(bool connected) async {
    await _preferenceStore.write(prefConnectedKey, connected ? 'true' : 'false');
  }

  Future<int> getTargetSteps() async {
    final raw = await _preferenceStore.read(prefTargetStepsKey);
    final parsed = int.tryParse(raw ?? '');
    if (parsed == null) return defaultTargetSteps;
    return parsed.clamp(minTargetSteps, maxTargetSteps);
  }

  Future<void> setTargetSteps(int targetSteps) async {
    final clamped = targetSteps.clamp(minTargetSteps, maxTargetSteps);
    await _preferenceStore.write(prefTargetStepsKey, clamped.toString());
  }

  Future<Map<String, String>> _readSourceMap(String key) async {
    final raw = await _preferenceStore.read(key);
    if (raw == null || raw.isEmpty) return {};
    try {
      final decoded = jsonDecode(raw);
      if (decoded is Map) {
        return decoded.map(
          (k, v) => MapEntry(k.toString(), v.toString()),
        );
      }
    } catch (_) {}
    return {};
  }

  Future<void> _setSourceForDate(String key, String dateIso, String source) async {
    final map = await _readSourceMap(key);
    map[dateIso] = source;
    // Giu toi da 60 ngay gan nhat de khong phinh bo nho SecureStorage
    if (map.length > 60) {
      final sortedKeys = map.keys.toList()..sort();
      final dropCount = map.length - 60;
      for (var i = 0; i < dropCount; i++) {
        map.remove(sortedKeys[i]);
      }
    }
    await _preferenceStore.write(key, jsonEncode(map));
  }

  Future<String> getStepsSourceForDate(String dateIso) async {
    final map = await _readSourceMap(prefStepsSourceMapKey);
    return map[dateIso] ?? sourceManual;
  }

  Future<void> setStepsSourceForDate(String dateIso, String source) {
    return _setSourceForDate(prefStepsSourceMapKey, dateIso, source);
  }

  Future<String> getSleepSourceForDate(String dateIso) async {
    final map = await _readSourceMap(prefSleepSourceMapKey);
    return map[dateIso] ?? sourceManual;
  }

  Future<void> setSleepSourceForDate(String dateIso, String source) {
    return _setSourceForDate(prefSleepSourceMapKey, dateIso, source);
  }

  Future<bool> hasReadPermissions() async {
    if (!_isAndroid) return false;
    try {
      await _adapter.configure();
      final granted = await _adapter.hasPermissions(
        readTypes,
        permissions: readPermissions,
      );
      return granted == true;
    } catch (_) {
      return false;
    }
  }

  Future<void> installHealthConnect() async {
    if (!_isAndroid) return;
    try {
      await _adapter.installHealthConnect();
    } catch (_) {}
  }

  /// Xin quyen READ cho 3 nhom du lieu Health Connect sau khi UI da hien thi Rationale dialog.
  Future<bool> requestHealthPermissionsWithRationale() async {
    final availability = await getAvailabilityStatus();
    if (availability != HealthConnectAvailabilityStatus.available) {
      return false;
    }
    try {
      await _adapter.configure();
      final alreadyGranted = await _adapter.hasPermissions(
        readTypes,
        permissions: readPermissions,
      );
      if (alreadyGranted == true) {
        await setConnectedPreference(true);
        return true;
      }
      final granted = await _adapter.requestAuthorization(
        readTypes,
        permissions: readPermissions,
      );
      await setConnectedPreference(granted);
      return granted;
    } catch (_) {
      return false;
    }
  }

  Future<DailyHealthSnapshot> fetchTodaySnapshot({
    double heightCm = 172.0,
  }) async {
    final now = _nowProvider();
    final dayStart = DateTime(now.year, now.month, now.day);
    final dateIso = formatDateIso(dayStart);
    final availability = await getAvailabilityStatus();
    if (availability != HealthConnectAvailabilityStatus.available) {
      return DailyHealthSnapshot(
        logDateIso: dateIso,
        stepsCount: 0,
        distanceKm: 0.0,
        activeCaloriesKcal: 0,
        sleepHours: 0.0,
        source: sourceHealthConnect,
      );
    }

    await _adapter.configure();
    final sleepWindowStart = dayStart.subtract(const Duration(hours: 6));
    List<HealthDataPoint> points = const [];
    try {
      points = await _adapter.getHealthDataFromTypes(
        types: const [
          HealthDataType.SLEEP_ASLEEP,
          HealthDataType.SLEEP_SESSION,
          HealthDataType.ACTIVE_ENERGY_BURNED,
        ],
        startTime: sleepWindowStart,
        endTime: now,
      );
    } catch (_) {
      points = const [];
    }

    return _buildSnapshotForDay(
      dayStart: dayStart,
      dayEnd: now,
      prefetchedPoints: points,
      heightCm: heightCm,
    );
  }

  Future<List<DailyHealthSnapshot>> fetchLast7DaysSnapshots({
    double heightCm = 172.0,
  }) async {
    final now = _nowProvider();
    final todayStart = DateTime(now.year, now.month, now.day);
    final availability = await getAvailabilityStatus();
    if (availability != HealthConnectAvailabilityStatus.available) {
      return [
        for (var i = 6; i >= 0; i--)
          DailyHealthSnapshot(
            logDateIso: formatDateIso(todayStart.subtract(Duration(days: i))),
            stepsCount: 0,
            distanceKm: 0.0,
            activeCaloriesKcal: 0,
            sleepHours: 0.0,
            source: sourceHealthConnect,
          ),
      ];
    }

    await _adapter.configure();
    final earliestStart =
        todayStart.subtract(const Duration(days: 6, hours: 6));
    List<HealthDataPoint> allPoints = const [];
    try {
      allPoints = await _adapter.getHealthDataFromTypes(
        types: const [
          HealthDataType.SLEEP_ASLEEP,
          HealthDataType.SLEEP_SESSION,
          HealthDataType.ACTIVE_ENERGY_BURNED,
        ],
        startTime: earliestStart,
        endTime: now,
      );
    } catch (_) {
      allPoints = const [];
    }

    final snapshots = <DailyHealthSnapshot>[];
    for (var i = 6; i >= 0; i--) {
      final dayStart = todayStart.subtract(Duration(days: i));
      final dayEnd =
          i == 0 ? now : dayStart.add(const Duration(days: 1)).subtract(
                const Duration(milliseconds: 1),
              );
      final snap = await _buildSnapshotForDay(
        dayStart: dayStart,
        dayEnd: dayEnd,
        prefetchedPoints: allPoints,
        heightCm: heightCm,
      );
      snapshots.add(snap);
    }
    return snapshots;
  }

  Future<DailyHealthSnapshot> _buildSnapshotForDay({
    required DateTime dayStart,
    required DateTime dayEnd,
    required List<HealthDataPoint> prefetchedPoints,
    required double heightCm,
  }) async {
    final dateIso = formatDateIso(dayStart);

    var steps = 0;
    try {
      final total = await _adapter.getTotalStepsInInterval(
        dayStart,
        dayEnd,
        includeManualEntry: true,
      );
      if (total != null && total > 0) {
        steps = total;
      }
    } catch (_) {
      steps = 0;
    }

    // Fallback neu getTotalStepsInInterval khong tra ve du lieu
    if (steps == 0) {
      try {
        final stepPoints = await _adapter.getHealthDataFromTypes(
          types: const [HealthDataType.STEPS],
          startTime: dayStart,
          endTime: dayEnd,
        );
        var sumSteps = 0;
        for (final pt in stepPoints) {
          final v = pt.value;
          if (v is NumericHealthValue) {
            sumSteps += v.numericValue.round();
          }
        }
        steps = math.max(0, sumSteps);
      } catch (_) {}
    }

    // Active Calories burned trong ngay [dayStart, dayEnd]
    double activeCaloriesSum = 0.0;
    final asleepIntervals = <(DateTime, DateTime)>[];
    final sessionIntervals = <(DateTime, DateTime)>[];

    // Giac ngu duoc quy ve ngay thuc day: (dayStart - 6h .. dayStart + 18h]
    final sleepWindowStart = dayStart.subtract(const Duration(hours: 6));
    final sleepWindowEnd = dayStart.add(const Duration(hours: 18));

    for (final pt in prefetchedPoints) {
      if (pt.type == HealthDataType.ACTIVE_ENERGY_BURNED) {
        final overlapsDay =
            !pt.dateTo.isBefore(dayStart) && !pt.dateFrom.isAfter(dayEnd);
        if (overlapsDay) {
          final v = pt.value;
          if (v is NumericHealthValue) {
            activeCaloriesSum += v.numericValue.toDouble();
          }
        }
      } else if (pt.type == HealthDataType.SLEEP_ASLEEP ||
          pt.type == HealthDataType.SLEEP_SESSION) {
        final endsInDayWindow = pt.dateTo.isAfter(sleepWindowStart) &&
            !pt.dateTo.isAfter(sleepWindowEnd);
        if (!endsInDayWindow) continue;

        final durationMin = pt.dateTo.difference(pt.dateFrom).inMinutes;
        if (durationMin > 0) {
          if (pt.type == HealthDataType.SLEEP_ASLEEP) {
            asleepIntervals.add((pt.dateFrom, pt.dateTo));
          } else {
            sessionIntervals.add((pt.dateFrom, pt.dateTo));
          }
        } else {
          final v = pt.value;
          if (v is NumericHealthValue && v.numericValue > 0) {
            final end = pt.dateFrom.add(
              Duration(minutes: v.numericValue.round()),
            );
            if (pt.type == HealthDataType.SLEEP_ASLEEP) {
              asleepIntervals.add((pt.dateFrom, end));
            } else {
              sessionIntervals.add((pt.dateFrom, end));
            }
          }
        }
      }
    }

    // Uu tien SLEEP_ASLEEP; neu khong co moi dung SLEEP_SESSION (gop interval tranh dem trung)
    final selectedSleepIntervals =
        asleepIntervals.isNotEmpty ? asleepIntervals : sessionIntervals;
    final totalSleepMinutes = _sumMergedMinutes(selectedSleepIntervals);
    final sleepHours = ((totalSleepMinutes / 60.0) * 10).round() / 10.0;

    final distanceKm = DailyHealthSnapshot.estimateDistanceKm(
      steps,
      heightCm: heightCm,
    );

    return DailyHealthSnapshot(
      logDateIso: dateIso,
      stepsCount: steps,
      distanceKm: distanceKm,
      activeCaloriesKcal: math.max(0, activeCaloriesSum.round()),
      sleepHours: math.max(0.0, sleepHours),
      source: sourceHealthConnect,
    );
  }

  /// Gop cac khoang thoi gian giac ngu chong cheo de tranh tinh trung giua nhieu app/thiet bi.
  static int _sumMergedMinutes(List<(DateTime, DateTime)> intervals) {
    if (intervals.isEmpty) return 0;
    final sorted = List<(DateTime, DateTime)>.from(intervals)
      ..sort((a, b) => a.$1.compareTo(b.$1));
    var currentStart = sorted.first.$1;
    var currentEnd = sorted.first.$2;
    var totalMinutes = 0;

    for (var i = 1; i < sorted.length; i++) {
      final next = sorted[i];
      if (!next.$1.isAfter(currentEnd)) {
        if (next.$2.isAfter(currentEnd)) {
          currentEnd = next.$2;
        }
      } else {
        totalMinutes += math.max(0, currentEnd.difference(currentStart).inMinutes);
        currentStart = next.$1;
        currentEnd = next.$2;
      }
    }
    totalMinutes += math.max(0, currentEnd.difference(currentStart).inMinutes);
    return totalMinutes;
  }

  /// Ngat ket noi Health Connect: thu hoi quyen an toan (bo qua loi neu khong ho tro) va luu connected=false.
  Future<void> disconnect() async {
    try {
      if (_isAndroid) {
        await _adapter.configure();
        await _adapter.revokePermissions();
      }
    } catch (_) {
      // Khong chan luong ngat ket noi neu thiet bi khong ho tro thu hoi tu dong
    } finally {
      await setConnectedPreference(false);
    }
  }
}

final healthConnectBridgeProvider = Provider<HealthConnectBridge>((ref) {
  final storage = ref.watch(secureStorageProvider);
  return HealthConnectBridge(
    preferenceStore: SecureHealthPreferenceStore(storage),
  );
});
