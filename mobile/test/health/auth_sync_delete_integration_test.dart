// [OWNER: M1] End-to-End Integration Test (Register -> Offline -> Sync -> Export -> Delete) & Health Formula Coverage >= 90% (T-M1-16)
import 'dart:convert';
import 'dart:io';

import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/core/database/app_database.dart';
import 'package:vigorai_app/core/database/health_tables.drift.dart';
import 'package:vigorai_app/core/network/api_endpoints.dart';
import 'package:vigorai_app/core/network/dio_client.dart';
import 'package:vigorai_app/core/platform/photo_picker_service.dart';
import 'package:vigorai_app/core/platform/workmanager_reminder_service.dart';
import 'package:vigorai_app/core/sync/sync_queue_manager.dart';
import 'package:vigorai_app/features/auth_privacy/data/auth_repository.dart';
import 'package:vigorai_app/features/gym3d/data/asset_cache_manager.dart';
import 'package:vigorai_app/features/health/data/health_repository.dart';

class _MemorySecureStorage extends FlutterSecureStorage {
  final Map<String, String> _store = {};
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
      _store[key];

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
      _store.remove(key);
    } else {
      _store[key] = value;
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
    _store.remove(key);
  }

  @override
  Future<void> deleteAll({
    IOSOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    MacOsOptions? mOptions,
    WindowsOptions? wOptions,
  }) async {
    _store.clear();
  }
}

class _TempPhotoPickerService extends PhotoPickerService {
  final Directory rootDir;
  bool deletedProgress = false;
  bool deletedMeals = false;

  _TempPhotoPickerService(this.rootDir);

  @override
  Future<void> deleteAllPrivateProgressPhotos() async {
    deletedProgress = true;
    final dir = Directory('${rootDir.path}/${PhotoPickerService.progressPhotosFolderName}');
    if (await dir.exists()) await dir.delete(recursive: true);
  }

  @override
  Future<void> deleteAllPrivateMealPhotos() async {
    deletedMeals = true;
    final dir = Directory('${rootDir.path}/${PhotoPickerService.mealPhotosFolderName}');
    if (await dir.exists()) await dir.delete(recursive: true);
  }
}

class _FakeBackendServerInterceptor extends Interceptor {
  bool registered = false;
  bool deleted = false;
  final List<Map<String, dynamic>> pushedBatches = [];
  Map<String, dynamic> registeredUser = const {};

  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    final path = options.path;
    final method = options.method.toUpperCase();

    if (path == ApiEndpoints.register && method == 'POST') {
      final body = Map<String, dynamic>.from(options.data as Map);
      registered = true;
      registeredUser = {
        'id': 'u-e2e-001',
        'email': body['email'],
        'full_name': body['full_name'],
        'gender': body['gender'],
        'height_cm': body['height_cm'],
        'fitness_goal': body['fitness_goal'],
        'medical_disclaimer_accepted': body['medical_disclaimer_accepted'],
      };
      handler.resolve(
        Response<Map<String, dynamic>>(
          requestOptions: options,
          statusCode: 201,
          data: {
            'access_token': 'jwt-access-e2e',
            'refresh_token': 'jwt-refresh-e2e',
            'user': registeredUser,
          },
        ),
      );
      return;
    }

    if (path == ApiEndpoints.syncPush && method == 'POST') {
      final body = Map<String, dynamic>.from(options.data as Map);
      pushedBatches.add(body);
      final syncedIds = <String, List<String>>{};
      var totalApplied = 0;
      for (final key in const [
        'biometric_logs',
        'daily_health_logs',
        'supplement_schedules',
        'meal_logs',
        'workout_routines',
        'workout_sessions',
        'workout_sets',
      ]) {
        final items = (body[key] as List?) ?? const [];
        syncedIds[key] = items.map((e) => (e as Map)['id'].toString()).toList();
        totalApplied += items.length;
      }
      handler.resolve(
        Response<Map<String, dynamic>>(
          requestOptions: options,
          statusCode: 200,
          data: {
            'server_time_utc': DateTime.now().toUtc().toIso8601String(),
            'applied_count': totalApplied,
            'synced_ids': syncedIds,
          },
        ),
      );
      return;
    }

    if (path == ApiEndpoints.syncPull && method == 'GET') {
      final today = HealthRepository.todayIso();
      handler.resolve(
        Response<Map<String, dynamic>>(
          requestOptions: options,
          statusCode: 200,
          data: {
            'server_time_utc': DateTime.now().toUtc().toIso8601String(),
            'records': {
              'biometric_logs': const [],
              'daily_health_logs': [
                {
                  'id': 'daily-$today',
                  'log_date': today,
                  'steps_count': 9500,
                  'target_steps': 8000,
                  'distance_km': 7.1,
                  'active_calories_kcal': 380,
                  'water_ml': 0,
                  'target_water_ml': 2450,
                  'sleep_hours': 0.0,
                  'updated_at': DateTime.now().toUtc().subtract(const Duration(minutes: 5)).toIso8601String(),
                }
              ],
              'supplement_schedules': const [],
              'meal_logs': const [],
              'workout_routines': const [],
              'workout_sessions': const [],
              'workout_sets': const [],
            },
          },
        ),
      );
      return;
    }

    if (path == ApiEndpoints.exportMe && method == 'GET') {
      handler.resolve(
        Response<Map<String, dynamic>>(
          requestOptions: options,
          statusCode: 200,
          data: {
            'exported_at': DateTime.now().toUtc().toIso8601String(),
            'user': registeredUser,
            'biometric_logs': const [],
          },
        ),
      );
      return;
    }

    if (path == ApiEndpoints.deleteMe && method == 'DELETE') {
      deleted = true;
      handler.resolve(
        Response<Map<String, dynamic>>(
          requestOptions: options,
          statusCode: 200,
          data: {'status': 'deleted', 'message': 'OK'},
        ),
      );
      return;
    }

    handler.next(options);
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('T-M1-16 E2E Integration: Register -> Offline Health -> Sync -> Export -> Delete', () {
    test('executes full account lifecycle cleanly with offline Drift + Sync LWW + cleanup', () async {
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);
      final tempDir = await Directory.systemTemp.createTemp('vigorai_e2e_');
      addTearDown(() async {
        if (await tempDir.exists()) {
          await tempDir.delete(recursive: true);
        }
      });

      final storage = _MemorySecureStorage();
      final dio = Dio(BaseOptions(baseUrl: 'https://vigorai-production.up.railway.app'));
      final fakeServer = _FakeBackendServerInterceptor();
      dio.interceptors.add(fakeServer);

      final photoPicker = _TempPhotoPickerService(tempDir);
      final cacheManager = AssetCacheManager(cacheDirectoryResolver: () async => tempDir);
      final authRepo = AuthRepository(
        dio,
        storage,
        db,
        photoPicker,
        cacheManager,
        () async => tempDir,
      );
      final syncManager = SyncQueueManager(db, dio, storage);
      final intakeStore = SupplementIntakeStore(directoryResolver: () async => tempDir);
      final healthRepo = HealthRepository(db, dio, intakeStore, syncManager);

      // 1. Register requires disclaimer
      await expectLater(
        () => authRepo.register(
          email: 'e2e@vigorai.app',
          password: 'Password123!',
          fullName: 'E2E Runner',
          gender: 'MALE',
          heightCm: 175,
          fitnessGoal: 'BULK',
          medicalDisclaimerAccepted: false,
        ),
        throwsA(isA<StateError>()),
      );

      final profile = await authRepo.register(
        email: 'e2e@vigorai.app',
        password: 'Password123!',
        fullName: 'E2E Runner',
        gender: 'MALE',
        heightCm: 175,
        fitnessGoal: 'BULK',
        medicalDisclaimerAccepted: true,
      );
      await authRepo.acceptMedicalDisclaimer();
      expect(fakeServer.registered, isTrue);
      expect(profile.email, 'e2e@vigorai.app');
      expect(await storage.read(key: StorageKeys.accessToken), 'jwt-access-e2e');

      // 2. Create offline health records & private photos + 3D cache file
      await healthRepo.saveBiometric(
        weightKg: 72.5,
        heightCm: 175.0,
        bodyFatPct: 16.5,
        muscleMassKg: 33.2,
        circumferencesCm: {'waist_cm': 81.0},
      );
      await healthRepo.addWaterMl(deltaMl: 500, weightKg: 72.5);
      await healthRepo.saveSleepLog(sleepHours: 7.5, qualityScore: 4);
      await healthRepo.saveMealLog(
        mealType: 'LUNCH',
        title: 'Ức gà cơm trắng',
        calories: 520,
        proteinG: 48,
        carbsG: 56,
        fatG: 9,
      );
      final suppId = await healthRepo.saveSupplementSchedule(
        name: 'Creatine',
        dosageLabel: '5g',
        reminderTimeHhMm: '08:00',
      );
      await healthRepo.setSupplementTakenToday(suppId, true);

      final cacheDir = Directory('${tempDir.path}/3d_assets');
      await cacheDir.create(recursive: true);
      final cachedGlb = File('${cacheDir.path}/lat_pulldown.glb');
      await cachedGlb.writeAsBytes([1, 2, 3, 4]);

      final pendingBefore = await syncManager.countPendingChanges();
      expect(pendingBefore, 4); // biometric, dailyHealth, meal, supplement

      // 3. Push/Pull sync (keeps local water 500ml newer than server and merges max steps 9500)
      final report = await syncManager.syncNow();
      expect(report.isSuccess, isTrue);
      expect(report.pushedCount, 4);
      expect(report.pulledCount, greaterThanOrEqualTo(1));
      expect(await syncManager.countPendingChanges(), 0);
      expect(fakeServer.pushedBatches, hasLength(1));

      final syncedDaily = await db.select(db.dailyHealthLogsTable).getSingle();
      expect(syncedDaily.waterMl, 500);
      expect(syncedDaily.stepsCount, 9500);

      // 4. Export JSON before deletion
      final exportedFile = await authRepo.exportUserDataToJsonFile();
      expect(await exportedFile.exists(), isTrue);
      final exportedJson = jsonDecode(await exportedFile.readAsString()) as Map<String, dynamic>;
      expect((exportedJson['user'] as Map)['email'], 'e2e@vigorai.app');

      // 5. Cascade Delete clears backend + secure storage + Drift DB + private folders + 3D cache
      await authRepo.deleteAccountAndLocalData();
      expect(fakeServer.deleted, isTrue);
      expect(photoPicker.deletedProgress, isTrue);
      expect(photoPicker.deletedMeals, isTrue);
      expect(await cachedGlb.exists(), isFalse);
      expect(await storage.read(key: StorageKeys.accessToken), isNull);
      expect(await db.select(db.biometricLogsTable).get(), isEmpty);
      expect(await db.select(db.dailyHealthLogsTable).get(), isEmpty);
      expect(await db.select(db.mealLogsTable).get(), isEmpty);
      expect(await db.select(db.supplementSchedulesTable).get(), isEmpty);
    });
  });

  group('T-M1-16 Health Domain Model & Formula Coverage (>= 90%)', () {
    test('covers BiometricLogModel edge cases, copyWith and JSON round-trip', () {
      expect(BiometricLogModel.calculateBmi(70.0, 0.0), 0.0);
      expect(BiometricLogModel.calculateMovingAverage7Day(const []), isEmpty);

      final now = DateTime.utc(2026, 12, 13, 8, 0);
      final bio = BiometricLogModel.fromJson({
        'id': 'b-1',
        'weight_kg': 71.2,
        'body_fat_pct': 15.8,
        'muscle_mass_kg': 32.5,
        'bmi': 23.2,
        'circumferences_cm': {'waist_cm': 80.5},
        'logged_date': '2026-12-13',
        'sync_status': 'SYNCED',
        'updated_at': now.toIso8601String(),
      });
      final copiedNoArgs = bio.copyWith();
      expect(copiedNoArgs.weightKg, bio.weightKg);

      final bioFallbackDates = BiometricLogModel.fromJson({
        'weight_kg': 70.0,
        'bmi': 22.9,
        'logged_date': '2026-12-13',
        'deleted_at': now.toIso8601String(),
      });
      expect(bioFallbackDates.deletedAt, now);

      final copied = bio.copyWith(
        weightKg: 70.8,
        bodyFatPct: 15.2,
        muscleMassKg: 32.8,
        bmi: 23.1,
        circumferencesCm: const {'waist_cm': 79.5},
        loggedDateIso: '2026-12-14',
        syncStatus: 'PENDING_UPDATE',
        updatedAt: now.add(const Duration(hours: 1)),
        deletedAt: now.add(const Duration(hours: 2)),
      );
      expect(copied.toJson()['weight_kg'], 70.8);
      expect(copied.toJson()['deleted_at'], isNotNull);
    });

    test('covers DailyHealthModel BMR/TDEE/Macro/Sleep/Water & JSON round-trip', () {
      final maleBmr = DailyHealthModel.calculateBmrMifflinStJeor(
        weightKg: 70,
        heightCm: 175,
        ageYears: 25,
        gender: 'MALE',
      );
      final femaleBmr = DailyHealthModel.calculateBmrMifflinStJeor(
        weightKg: 55,
        heightCm: 162,
        ageYears: 25,
        gender: 'FEMALE',
      );
      expect(maleBmr, 1673.75);
      expect(femaleBmr, 1276.5);

      final bulkCal = DailyHealthModel.calculateTargetCalories(
        bmr: maleBmr,
        activityLevel: 'VERY_ACTIVE',
        fitnessGoal: 'BULK',
      );
      final cutCal = DailyHealthModel.calculateTargetCalories(
        bmr: maleBmr,
        activityLevel: 'SEDENTARY',
        fitnessGoal: 'CUT',
      );
      final maintainCal = DailyHealthModel.calculateTargetCalories(
        bmr: maleBmr,
        activityLevel: 'ACTIVE',
        fitnessGoal: 'MAINTAIN',
      );
      expect(bulkCal, greaterThan(maintainCal));
      expect(cutCal, greaterThanOrEqualTo(maleBmr));

      final macrosZeroWeight = DailyHealthModel.calculateMacroTargets(
        weightKg: 0,
        targetCalories: 2200,
      );
      expect(macrosZeroWeight.proteinG, 140);
      expect(macrosZeroWeight.fatG, 61);
      expect(macrosZeroWeight.carbsG, greaterThan(0));

      expect(DailyHealthModel.classifySleepStatus(0), 'Chưa ghi nhận');
      expect(DailyHealthModel.classifySleepStatus(5.5), 'Thiếu ngủ');
      expect(DailyHealthModel.classifySleepStatus(7.5), 'Đạt chuẩn 7–9h');
      expect(DailyHealthModel.classifySleepStatus(10.0), 'Ngủ bù');

      final now = DateTime.utc(2026, 12, 13, 9, 0);
      final dailyFallback = DailyHealthModel.fromJson({
        'log_date': '2026-12-13',
      });
      expect(dailyFallback.copyWith().logDateIso, '2026-12-13');

      final daily = DailyHealthModel.fromJson({
        'log_date': '2026-12-13',
        'steps_count': 4200,
        'target_steps': 8500,
        'distance_km': 3.1,
        'active_calories_kcal': 180,
        'water_ml': 1250,
        'target_water_ml': 2600,
        'sleep_hours': 7.8,
        'sleep_quality_score': 5,
        'updated_at': now.toIso8601String(),
      });
      final copied = daily.copyWith(
        stepsCount: 6000,
        distanceKm: 4.5,
        activeCaloriesKcal: 250,
        waterMl: 1750,
        targetWaterMl: 3000,
        sleepHours: 8.0,
        sleepQualityScore: 4,
        syncStatus: 'PENDING_UPDATE',
        updatedAt: now.add(const Duration(minutes: 10)),
      );
      expect(copied.toJson()['steps_count'], 6000);
      expect(copied.toJson()['sleep_quality_score'], 4);
    });

    test('covers MealLogModel & SupplementScheduleModel helpers and JSON round-trip', () {
      expect(
        MealLogModel.extractTitleFromDetectedItems(
          jsonEncode([
            {'name_vi': 'Phở bò'},
            {'class_code': 'EGG_BOILED'},
          ]),
        ),
        'Phở bò + EGG_BOILED',
      );
      expect(MealLogModel.extractTitleFromDetectedItems('bad-json', fallback: 'Mặc định'), 'Mặc định');

      final now = DateTime.utc(2026, 12, 13, 12, 0);
      final mealFallback = MealLogModel.fromJson({
        'id': 'm-fallback',
        'meal_type': 'SNACK',
        'total_calories': 100,
        'protein_g': 5,
        'carbs_g': 15,
        'fat_g': 2,
        'logged_at': now.toIso8601String(),
        'deleted_at': now.toIso8601String(),
      });
      expect(mealFallback.copyWith().deletedAt, now);

      final meal = MealLogModel.fromJson({
        'id': 'm-1',
        'meal_type': 'LUNCH',
        'title': 'Cơm gà',
        'ai_detected_items': [
          {'name_vi': 'Cơm gà', 'calories': 520}
        ],
        'total_calories': 520,
        'protein_g': 42,
        'carbs_g': 58,
        'fat_g': 11,
        'logged_at': now.toIso8601String(),
        'updated_at': now.toIso8601String(),
      });
      final updatedMeal = meal.copyWith(
        mealType: 'DINNER',
        title: 'Cơm gà xé',
        localImagePath: '/tmp/meal.jpg',
        aiDetectedItemsJson: '[]',
        totalCalories: 480,
        proteinG: 40,
        carbsG: 50,
        fatG: 10,
        loggedAt: now,
        syncStatus: 'PENDING_UPDATE',
        updatedAt: now,
        deletedAt: now,
      );
      expect(updatedMeal.toJson()['meal_type'], 'DINNER');
      expect(updatedMeal.toJson()['deleted_at'], isNotNull);

      final suppFallback = SupplementScheduleModel.fromJson({
        'id': 's-fallback',
        'supplement_name': 'Fish Oil',
        'dosage_label': '2 viên',
        'reminder_time': '20:00',
      });
      expect(suppFallback.copyWith().supplementName, 'Fish Oil');

      final supp = SupplementScheduleModel.fromJson({
        'id': 's-1',
        'supplement_name': 'Whey Isolate',
        'dosage_label': '1 muỗng',
        'reminder_time': '18:00',
        'workout_days_only': true,
        'is_active': true,
        'taken_today': true,
        'updated_at': now.toIso8601String(),
      });
      final updatedSupp = supp.copyWith(
        supplementName: 'Creatine',
        dosageLabel: '5g',
        reminderTimeHhMm: '08:00',
        workoutDaysOnly: false,
        isActive: false,
        takenToday: false,
        syncStatus: 'PENDING_DELETE',
        updatedAt: now,
      );
      expect(updatedSupp.toJson()['supplement_name'], 'Creatine');
      expect(updatedSupp.toJson()['is_active'], isFalse);
    });
  });
}
