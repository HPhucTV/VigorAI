// [OWNER: M1] Regression & Unit Tests for Auth/Profile/FoodScan Fixes
import 'dart:convert';
import 'dart:io';

import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:vigorai_app/core/database/app_database.dart';
import 'package:vigorai_app/core/network/api_endpoints.dart';
import 'package:vigorai_app/core/network/dio_client.dart';
import 'package:vigorai_app/core/platform/photo_picker_service.dart';
import 'package:vigorai_app/core/theme/app_theme.dart';
import 'package:vigorai_app/features/auth_privacy/data/auth_repository.dart';
import 'package:vigorai_app/features/auth_privacy/data/user_fitness_profile.dart';
import 'package:vigorai_app/features/auth_privacy/presentation/auth_controller.dart';
import 'package:vigorai_app/features/gym3d/data/asset_cache_manager.dart';
import 'package:vigorai_app/features/gym3d/data/exercise_repository.dart';
import 'package:vigorai_app/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart';
import 'package:vigorai_app/features/health/food_scan/data/food_scan_repository.dart';
import 'package:vigorai_app/features/health/food_scan/data/local_food_text_estimator.dart';
import 'package:vigorai_app/features/health/food_scan/presentation/food_scan_screen.dart';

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

class _NoopPhotoPickerService extends PhotoPickerService {
  bool deletedProgress = false;
  bool deletedMeals = false;

  @override
  Future<void> deleteAllPrivateProgressPhotos() async {
    deletedProgress = true;
  }

  @override
  Future<void> deleteAllPrivateMealPhotos() async {
    deletedMeals = true;
  }
}

class _TrackingAssetCacheManager extends AssetCacheManager {
  bool clearCalled = false;

  _TrackingAssetCacheManager({required super.cacheDirectoryResolver});

  @override
  Future<void> clearAllCachedAssets() async {
    clearCalled = true;
    await super.clearAllCachedAssets();
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('Food Scan Small & Large Gram Scaling', () {
    test('DetectedFoodItemModel.scaleToGrams(5.0) preserves 5.0g and scales macros accurately', () {
      const candy = DetectedFoodItemModel(
        classCode: 'CANDY_KOPIKO',
        nameVi: 'Kẹo cà phê Kopiko',
        confidence: 0.91,
        bboxNorm: [0.2, 0.2, 0.5, 0.5],
        baseEstimatedGrams: 10.0,
        baseCalories: 40.0,
        baseCaloriesMin: 35,
        baseCaloriesMax: 45,
        baseProteinG: 0.4,
        baseCarbsG: 8.4,
        baseFatG: 0.6,
        adjustedGrams: 10.0,
      );

      final scaled5g = candy.scaleToGrams(5.0);
      expect(scaled5g.adjustedGrams, 5.0);
      expect(scaled5g.calories, 20.0);
      expect(scaled5g.proteinG, 0.2);
      expect(scaled5g.carbsG, 4.2);
      expect(scaled5g.fatG, 0.3);

      expect(candy.scaleToGrams(0.2).adjustedGrams, 1.0);
      expect(candy.scaleToGrams(2000.0).adjustedGrams, 1500.0);
    });

    testWidgets('FoodScanScreen slider bounds work for 6g candy and 800g dish without assertion failure', (tester) async {
      final result = FoodAnalyzeResultModel(
        inferenceTimeMs: 42,
        modelVersion: 'yolov8s-food',
        disclaimer: 'Ước tính tham khảo.',
        detectedItems: const [
          DetectedFoodItemModel(
            classCode: 'CANDY_KOPIKO',
            nameVi: 'Kẹo Kopiko',
            confidence: 0.90,
            bboxNorm: [0.1, 0.1, 0.3, 0.3],
            baseEstimatedGrams: 6.0,
            baseCalories: 24.0,
            baseCaloriesMin: 20,
            baseCaloriesMax: 30,
            baseProteinG: 0.2,
            baseCarbsG: 5.0,
            baseFatG: 0.3,
            adjustedGrams: 6.0,
          ),
          DetectedFoodItemModel(
            classCode: 'HOTPOT_DISH',
            nameVi: 'Nồi lẩu thập cẩm',
            confidence: 0.88,
            bboxNorm: [0.4, 0.2, 0.9, 0.8],
            baseEstimatedGrams: 800.0,
            baseCalories: 960.0,
            baseCaloriesMin: 860,
            baseCaloriesMax: 1060,
            baseProteinG: 64.0,
            baseCarbsG: 72.0,
            baseFatG: 42.0,
            adjustedGrams: 800.0,
          ),
        ],
      );

      await tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            home: FoodScanScreen(initialResult: result),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      final sliders = tester.widgetList<Slider>(find.byType(Slider)).toList();
      expect(sliders.length, 2);

      // 6g candy slider: min=1.0, max=200.0, value=6.0, divisions=199
      expect(sliders[0].min, 1.0);
      expect(sliders[0].max, 200.0);
      expect(sliders[0].value, 6.0);
      expect(sliders[0].divisions, 199);

      // 800g dish slider: min=10.0, max=800.0, value=800.0, divisions=79
      expect(sliders[1].min, 10.0);
      expect(sliders[1].max, 800.0);
      expect(sliders[1].value, 800.0);
      expect(sliders[1].divisions, 79);
    });
  });

  group('AuthRepository Account Deletion & JSON Export', () {
    late Directory tempDir;

    setUp(() async {
      tempDir = await Directory.systemTemp.createTemp('vigorai_m1_auth_test_');
    });

    tearDown(() async {
      if (await tempDir.exists()) {
        await tempDir.delete(recursive: true);
      }
    });

    test('deleteAccountAndLocalData invokes AssetCacheManager.clearAllCachedAssets', () async {
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);

      final storage = _MemorySecureStorage();
      await storage.write(key: StorageKeys.accessToken, value: 'tok');

      final cacheDir = Directory(p.join(tempDir.path, '3d_assets'));
      await cacheDir.create(recursive: true);
      final cachedGlb = File(p.join(cacheDir.path, 'squat.glb'));
      await cachedGlb.writeAsBytes([1, 2, 3, 4]);

      final cacheMgr = _TrackingAssetCacheManager(
        cacheDirectoryResolver: () async => tempDir,
      );
      final picker = _NoopPhotoPickerService();

      var deleteCalled = false;
      final dio = Dio(BaseOptions(baseUrl: 'https://test.local'));
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            if (options.path == ApiEndpoints.deleteMe &&
                options.method == 'DELETE') {
              deleteCalled = true;
              handler.resolve(
                Response<Map<String, dynamic>>(
                  requestOptions: options,
                  statusCode: 200,
                  data: {'status': 'deleted'},
                ),
              );
              return;
            }
            handler.next(options);
          },
        ),
      );

      final repo = AuthRepository(
        dio,
        storage,
        db,
        picker,
        cacheMgr,
        () async => tempDir,
      );

      await repo.deleteAccountAndLocalData();

      expect(deleteCalled, isTrue);
      expect(cacheMgr.clearCalled, isTrue);
      expect(await cacheDir.exists(), isFalse);
      expect(picker.deletedProgress, isTrue);
      expect(picker.deletedMeals, isTrue);
      expect(await storage.read(key: StorageKeys.accessToken), isNull);
    });

    test('exportUserDataToJsonFile writes vigorai_export_*.json with user profile & db summary', () async {
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);

      final storage = _MemorySecureStorage();
      final repo = AuthRepository(
        Dio(BaseOptions(baseUrl: 'https://test.local')),
        storage,
        db,
        _NoopPhotoPickerService(),
        null,
        () async => tempDir,
      );
      await repo.saveCachedUserProfile(
        const AuthUserProfile(
          id: 'u-export-1',
          email: 'athlete@vigorai.app',
          fullName: 'Trần Minh',
        ),
      );

      final file = await repo.exportUserDataToJsonFile();
      expect(await file.exists(), isTrue);
      expect(p.basename(file.path), startsWith('vigorai_export_'));
      expect(p.basename(file.path), endsWith('.json'));

      final decoded = jsonDecode(await file.readAsString()) as Map<String, dynamic>;
      expect(decoded['user']['email'], 'athlete@vigorai.app');
      expect(decoded['db_summary'], isA<Map<String, dynamic>>());
    });
  });

  group('UserFitnessProfile Avatar Restoration & AuthController Session Expiry', () {
    test('resolvedAvatarPreset maps explicit code and falls back to recommendedAvatarPreset', () {
      const explicitFemale = UserFitnessProfile(
        gender: 'FEMALE',
        preferredAvatarCode: 'FEMALE_TONED',
      );
      expect(explicitFemale.resolvedAvatarPreset, BodyAvatarPreset.femaleToned);

      const unknownCode = UserFitnessProfile(
        gender: 'FEMALE',
        heightCm: 162,
        currentWeightKg: 78,
        somatotype: Somatotype.endomorph,
        bodyFatPreset: BodyFatPreset.higherFat,
        preferredAvatarCode: 'UNKNOWN_CODE',
      );
      expect(unknownCode.resolvedAvatarPreset, BodyAvatarPreset.femaleCurvy);
    });

    test('userFitnessProfileProvider restores bodyAvatarPresetProvider from saved JSON', () async {
      final storage = _MemorySecureStorage();
      await storage.write(
        key: StorageKeys.fitnessProfileJson,
        value: jsonEncode(
          const UserFitnessProfile(
            gender: 'FEMALE',
            preferredAvatarCode: 'FEMALE_SLIM',
          ).toJson(),
        ),
      );

      final container = ProviderContainer(
        overrides: [
          secureStorageProvider.overrideWithValue(storage),
        ],
      );
      addTearDown(container.dispose);

      // Trigger provider creation & wait for async restore()
      container.read(userFitnessProfileProvider);
      await Future<void>.delayed(const Duration(milliseconds: 50));

      expect(
        container.read(bodyAvatarPresetProvider),
        BodyAvatarPreset.femaleSlim,
      );

      await container.read(userFitnessProfileProvider.notifier).saveProfile(
            const UserFitnessProfile(
              gender: 'MALE',
              preferredAvatarCode: 'MALE_BULK',
            ),
          );
      expect(
        container.read(bodyAvatarPresetProvider),
        BodyAvatarPreset.maleBulk,
      );
    });

    test('AuthController.handleSessionExpired clears user and sets Vietnamese message', () {
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);
      final repo = AuthRepository(
        Dio(),
        _MemorySecureStorage(),
        db,
        _NoopPhotoPickerService(),
      );
      final ctrl = AuthController(repo);
      ctrl.handleSessionExpired();

      expect(ctrl.state.isAuthenticated, isFalse);
      expect(ctrl.state.user, isNull);
      expect(
        ctrl.state.errorMessage,
        'Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.',
      );
    });
  });

  group('Manual Food & Ingredient Calorie Estimator', () {
    test('LocalFoodTextEstimator parses Vietnamese foods, drinks, zero-sugar and units', () {
      final res = LocalFoodTextEstimator.estimateLocally(
        dishName: 'Bữa trưa gym',
        ingredientsText: '200g cơm trắng, 150g ức gà, 1 chai Coca Zero 330ml',
      );
      final items = (res['detected_items'] as List).cast<Map<String, dynamic>>();
      expect(items.length, 3);
      expect(items[0]['class_code'], 'WHITE_RICE');
      expect(items[0]['estimated_grams'], 200.0);
      expect(items[1]['class_code'], 'GRILLED_CHICKEN_BREAST');
      expect(items[1]['estimated_grams'], 150.0);
      expect(items[2]['class_code'], 'DRINK_COLA');
      expect(items[2]['calories'], 0.0);
      expect((items[2]['name_vi'] as String), contains('Không đường'));

      final lessTea = LocalFoodTextEstimator.estimateLocally(
        dishName: 'tra sua it duong 500ml',
      );
      final teaItem = (lessTea['detected_items'] as List).first as Map<String, dynamic>;
      expect(teaItem['class_code'], 'ING_MILK_TEA');
      expect(teaItem['estimated_grams'], 500.0);
      expect((teaItem['name_vi'] as String), contains('Ít đường'));
    });

    testWidgets('FoodScanScreen switches to Nhập tên món tab and calculates calories at 360dp + 1.3x', (tester) async {
      tester.view.devicePixelRatio = 1.0;
      tester.view.physicalSize = const Size(360, 780);
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final fakeDio = Dio(BaseOptions(baseUrl: 'https://test.local'));
      fakeDio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            if (options.path == ApiEndpoints.aiFoodAnalyzeText) {
              final body = options.data as Map<String, dynamic>;
              handler.resolve(
                Response<Map<String, dynamic>>(
                  requestOptions: options,
                  statusCode: 200,
                  data: LocalFoodTextEstimator.estimateLocally(
                    dishName: (body['dish_name'] ?? '').toString(),
                    ingredientsText: (body['ingredients_text'] ?? '').toString(),
                  ),
                ),
              );
              return;
            }
            handler.next(options);
          },
        ),
      );

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            foodScanRepositoryProvider.overrideWithValue(
              FoodScanRepository(fakeDio, _NoopPhotoPickerService()),
            ),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            builder: (context, child) => MediaQuery(
              data: MediaQuery.of(context).copyWith(
                textScaler: const TextScaler.linear(1.3),
              ),
              child: child!,
            ),
            home: const FoodScanScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Nhập tên món'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('Nhập tên & thành phần đồ ăn, thức uống'), findsOneWidget);

      await tester.enterText(find.byType(TextField).at(0), 'Bữa trưa gym');
      await tester.enterText(find.byType(TextField).at(1), '200g cơm trắng, 150g ức gà');
      await tester.pumpAndSettle();

      await tester.tap(find.text('Tính Calo'));
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.textContaining('Ước tính:'), findsOneWidget);
      expect(find.byType(Slider), findsNWidgets(2));
      expect(find.textContaining('Lưu vào Nhật ký'), findsOneWidget);
    });

    testWidgets('FoodScanScreen allows adding missing item directly on result section at 360dp + 1.3x', (tester) async {
      tester.view.devicePixelRatio = 1.0;
      tester.view.physicalSize = const Size(360, 780);
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final fakeDio = Dio(BaseOptions(baseUrl: 'https://test.local'));
      fakeDio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            if (options.path == ApiEndpoints.aiFoodCatalogSearch) {
              handler.resolve(
                Response<Map<String, dynamic>>(
                  requestOptions: options,
                  statusCode: 200,
                  data: <String, dynamic>{
                    'items': [
                      {
                        'class_code': 'BOILED_EGG',
                        'name_vi': 'Trứng gà luộc',
                        'kcal_per_100g': 155.0,
                        'protein_per_100g': 12.6,
                        'carbs_per_100g': 1.1,
                        'fat_per_100g': 10.6,
                        'default_serving_g': 50.0,
                        'unit_label': 'g',
                        'category': 'FOOD',
                      },
                    ],
                    'total': 1,
                  },
                ),
              );
              return;
            }
            handler.next(options);
          },
        ),
      );

      const initial = FoodAnalyzeResultModel(
        inferenceTimeMs: 20,
        modelVersion: 'yolov8s-gymfood-v2.8',
        disclaimer: 'Tham khảo.',
        detectedItems: [
          DetectedFoodItemModel(
            classCode: 'WHITE_RICE',
            nameVi: 'Cơm trắng',
            confidence: 0.92,
            bboxNorm: [0.1, 0.1, 0.8, 0.8],
            baseEstimatedGrams: 150.0,
            baseCalories: 195.0,
            baseCaloriesMin: 170,
            baseCaloriesMax: 220,
            baseProteinG: 4.0,
            baseCarbsG: 42.3,
            baseFatG: 0.5,
            adjustedGrams: 150.0,
          ),
        ],
      );

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            foodScanRepositoryProvider.overrideWithValue(
              FoodScanRepository(fakeDio, _NoopPhotoPickerService()),
            ),
          ],
          child: MaterialApp(
            theme: AppTheme.lightTheme,
            builder: (context, child) => MediaQuery(
              data: MediaQuery.of(context).copyWith(
                textScaler: const TextScaler.linear(1.3),
              ),
              child: child!,
            ),
            home: const FoodScanScreen(initialResult: initial),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.byType(Slider), findsOneWidget);
      final addBtn = find.text('Thêm món / thành phần');
      expect(addBtn, findsOneWidget);

      await tester.ensureVisible(addBtn);
      await tester.tap(addBtn);
      await tester.pumpAndSettle();

      await tester.tap(find.text('Trứng gà luộc'));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Thêm'));
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.byType(Slider), findsNWidgets(2));
      expect(find.textContaining('Trứng gà luộc'), findsOneWidget);
    });
  });
}
