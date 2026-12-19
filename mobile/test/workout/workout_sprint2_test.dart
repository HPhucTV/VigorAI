// [OWNER: M2] Unit Tests & Performance Benchmark cho Sprint 2 (1RM, Plate Calculator, Volume/Radar 1.000 sets < 300ms, Recovery 3D) (T-M2-09..12)
import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:drift/native.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/core/database/app_database.dart';
import 'package:vigorai_app/core/database/workout_tables.drift.dart';
import 'package:vigorai_app/core/theme/app_theme.dart';
import 'package:vigorai_app/features/ai_analytics/data/ai_analytics_repository.dart';
import 'package:vigorai_app/features/auth_privacy/data/user_fitness_profile.dart';
import 'package:vigorai_app/features/gym3d/data/exercise_coaching_guide.dart';
import 'package:vigorai_app/features/gym3d/data/exercise_repository.dart';
import 'package:vigorai_app/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart';
import 'package:vigorai_app/features/workout/data/workout_repository.dart';
import 'package:vigorai_app/features/workout/domain/smart_routine_generator.dart';
import 'package:vigorai_app/features/workout/domain/workout_calculators.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  group('WorkoutCalculators — 1RM Epley/Brzycki (F17)', () {
    test('returns exact weight for 1 rep and 0 for invalid inputs', () {
      expect(WorkoutCalculators.calculateEstimated1Rm(100.0, 1), 100.0);
      expect(WorkoutCalculators.calculateEstimated1Rm(0.0, 8), 0.0);
      expect(WorkoutCalculators.calculateEstimated1Rm(80.0, 0), 0.0);
    });

    test('uses average of Epley and Brzycki for 2..10 reps', () {
      // 100 kg x 5 reps: Epley = 100 * (1 + 5/30) = 116.6667, Brzycki = 100 * (36 / 32) = 112.5
      // Avg = 114.58
      expect(WorkoutCalculators.calculateEstimated1Rm(100.0, 5), 114.58);
      // 80 kg x 10 reps: Epley = 80 * 1.3333 = 106.67, Brzycki = 80 * 36/27 = 106.67
      expect(WorkoutCalculators.calculateEstimated1Rm(80.0, 10), 106.67);
    });

    test('uses Epley formula for > 10 reps', () {
      // 60 kg x 15 reps: 60 * (1 + 15/30) = 90.0
      expect(WorkoutCalculators.calculateEstimated1Rm(60.0, 15), 90.0);
    });
  });

  group('WorkoutCalculators — Visual Barbell Plate Calculator (F18)', () {
    test('decomposes 95 kg with 20 kg bar into 20 + 15 + 2.5 kg per side', () {
      final res = WorkoutCalculators.calculateBarbellPlates(
        targetWeightKg: 95.0,
        barWeightKg: 20.0,
      );
      expect(res.isExact, isTrue);
      expect(res.achievedWeightKg, 95.0);
      expect(res.perSidePlates, [20.0, 15.0, 2.5]);
      expect(res.warningMessage, isNull);
    });

    test('warns on odd weight indivisible by 1.25 kg per side and suggests nearest', () {
      final res = WorkoutCalculators.calculateBarbellPlates(
        targetWeightKg: 81.0,
        barWeightKg: 20.0,
      );
      expect(res.isExact, isFalse);
      expect(res.achievedWeightKg, 80.0);
      expect(res.nearestLowerKg, 80.0);
      expect(res.nearestHigherKg, 82.5);
      expect(res.warningMessage, isNotNull);
    });

    test('supports 15 kg female bar and 10 kg EZ bar', () {
      final female = WorkoutCalculators.calculateBarbellPlates(
        targetWeightKg: 45.0,
        barWeightKg: 15.0,
      );
      expect(female.isExact, isTrue);
      expect(female.perSidePlates, [15.0]);

      final belowBar = WorkoutCalculators.calculateBarbellPlates(
        targetWeightKg: 8.0,
        barWeightKg: 10.0,
      );
      expect(belowBar.isExact, isFalse);
      expect(belowBar.achievedWeightKg, 10.0);
    });
  });

  group('AiAnalyticsRepository — Recovery 3D & 1,000-set Benchmark (F20-F25)', () {
    test('maps muscle fatigue to canonical Green/Orange/Red recovery colors', () {
      expect(
        AiAnalyticsRepository.recoveryColorForFatigue(0.15),
        AppColors.muscleRecoveredGreen,
      );
      expect(
        AiAnalyticsRepository.recoveryColorForFatigue(0.45),
        AppColors.muscleSecondaryOrange,
      );
      expect(
        AiAnalyticsRepository.recoveryColorForFatigue(0.80),
        AppColors.musclePrimaryRed,
      );
      expect(
        AiAnalyticsRepository.newUserFallbackSnapshot().readinessScore,
        85.0,
      );
      expect(
        AiAnalyticsRepository.estimatedHoursToFullRecovery(
          MuscleMaterialIds.chest,
          0.5,
        ),
        greaterThan(24),
      );
    });

    test('aggregates Volume Load & 6-Axis Radar across 1,000 sets in < 300ms', () {
      final now = DateTime.utc(2026, 11, 20, 12, 0);
      final exercises = {
        'BARBELL_BENCH_PRESS': const ExerciseModel(
          id: 'ex-bench',
          code: 'BARBELL_BENCH_PRESS',
          nameVi: 'Đẩy ngực ngang',
          equipmentType: 'BARBELL',
          model3dGlbUrl: 'assets/3d_bundled/barbell_bench_press.glb',
          assetChecksum: 'abc',
          primaryMuscles: [MuscleMaterialIds.chest],
        ),
        'BARBELL_SQUAT': const ExerciseModel(
          id: 'ex-squat',
          code: 'BARBELL_SQUAT',
          nameVi: 'Squat',
          equipmentType: 'BARBELL',
          model3dGlbUrl: 'assets/3d_bundled/barbell_squat.glb',
          assetChecksum: 'def',
          primaryMuscles: [MuscleMaterialIds.quads, MuscleMaterialIds.glutes],
        ),
        'LAT_PULLDOWN': const ExerciseModel(
          id: 'ex-lat',
          code: 'LAT_PULLDOWN',
          nameVi: 'Kéo xô',
          equipmentType: 'CABLE',
          model3dGlbUrl: 'https://cdn.vigorai.app/exercises/lat_pulldown.glb',
          assetChecksum: 'ghi',
          primaryMuscles: [MuscleMaterialIds.backLats],
        ),
      };

      final sessions = <WorkoutSessionModel>[];
      final sets = <WorkoutSetModel>[];
      final codes = exercises.keys.toList();

      // 50 sessions x 20 sets = 1,000 sets
      for (var sIdx = 0; sIdx < 50; sIdx++) {
        final dt = now.subtract(Duration(days: sIdx % 25));
        final sessId = 'sess-$sIdx';
        sessions.add(
          WorkoutSessionModel(
            id: sessId,
            sessionTitle: 'Buổi tập #$sIdx',
            startedAt: dt,
            completedAt: dt.add(const Duration(minutes: 60)),
            durationSeconds: 3600,
            totalVolumeKg: 10000.0,
            status: 'COMPLETED',
            updatedAt: dt,
          ),
        );
        for (var j = 0; j < 20; j++) {
          final code = codes[(sIdx + j) % codes.length];
          sets.add(
            WorkoutSetModel(
              id: 'set-$sIdx-$j',
              sessionId: sessId,
              exerciseId: code,
              setNumber: j + 1,
              setType: j == 0 ? 'WARMUP' : 'NORMAL',
              weightKg: 80.0 + (j % 4) * 5.0,
              reps: 8,
              rpe: 8.0,
              estimated1rm: WorkoutCalculators.calculateEstimated1Rm(
                80.0 + (j % 4) * 5.0,
                8,
              ),
              completedAt: dt,
              updatedAt: dt,
            ),
          );
        }
      }

      final sw = Stopwatch()..start();
      final summary = AiAnalyticsRepository.aggregateAnalyticsFromData(
        sessions: sessions,
        sets: sets,
        exerciseByIdOrCode: exercises,
        periodDays: 90,
        now: now,
      );
      sw.stop();

      expect(sets.length, 1000);
      expect(sw.elapsedMilliseconds, lessThan(300));
      expect(summary.totalWorkingSets, 950); // 50 WARMUP excluded
      expect(summary.muscleRadarCounts['chest']!, greaterThan(0));
      expect(summary.muscleRadarCounts['legs']!, greaterThan(0));
      expect(summary.muscleRadarCounts['back']!, greaterThan(0));
      expect(summary.personalRecords, isNotEmpty);
      expect(summary.streakDays, greaterThan(0));
    });

    test('computes workout hydration bonus accurately when RPE is omitted or >= 7.0', () {
      final now = DateTime.utc(2026, 11, 21, 10, 0);
      final noRpeSets = [
        WorkoutSetModel(
          id: 's1',
          sessionId: 'sess-1',
          exerciseId: 'BARBELL_BENCH_PRESS',
          setNumber: 1,
          setType: 'NORMAL',
          weightKg: 80.0,
          reps: 8,
          rpe: null,
          completedAt: now,
          updatedAt: now,
        ),
      ];
      final highRpeSets = [
        WorkoutSetModel(
          id: 's2',
          sessionId: 'sess-2',
          exerciseId: 'BARBELL_BENCH_PRESS',
          setNumber: 1,
          setType: 'NORMAL',
          weightKg: 80.0,
          reps: 8,
          rpe: 7.5,
          completedAt: now,
          updatedAt: now,
        ),
      ];

      expect(
        WorkoutCalculators.calculateWorkoutHydrationBonusMl(
          durationSeconds: 30 * 60,
          sets: noRpeSets,
        ),
        500,
      );
      expect(
        WorkoutCalculators.calculateWorkoutHydrationBonusMl(
          durationSeconds: 30 * 60,
          sets: highRpeSets,
        ),
        750,
      );
      expect(
        WorkoutCalculators.calculateWorkoutHydrationBonusMl(
          durationSeconds: 60 * 60,
          sets: noRpeSets,
        ),
        750,
      );
    });

    test('excludes ABANDONED/deleted sessions, handles empty & pull-only ratio, and separates multi-year weeks', () {
      final now = DateTime.utc(2026, 11, 21, 12, 0);
      final exercises = {
        'LAT_PULLDOWN': const ExerciseModel(
          id: 'ex-lat',
          code: 'LAT_PULLDOWN',
          nameVi: 'Kéo xô',
          equipmentType: 'CABLE',
          model3dGlbUrl: 'assets/3d_bundled/lat_pulldown.glb',
          assetChecksum: 'abc',
          primaryMuscles: [MuscleMaterialIds.backLats],
        ),
      };

      // 1. Empty state -> pullPushRatio == 0.0
      final emptySummary = AiAnalyticsRepository.aggregateAnalyticsFromData(
        sessions: const [],
        sets: const [],
        exerciseByIdOrCode: exercises,
        now: now,
      );
      expect(emptySummary.pullPushRatio, 0.0);

      // 2. Two sessions from 2025-11-22 (364d ago, Monday 17/11/25) & 2026-11-16 (Monday 16/11/26), plus ABANDONED & soft-deleted sessions
      final d2025 = DateTime.utc(2025, 11, 22, 10, 0);
      final d2026 = DateTime.utc(2026, 11, 16, 10, 0);
      final sessions = [
        WorkoutSessionModel(
          id: 'sess-2025',
          sessionTitle: 'Old Back Day',
          startedAt: d2025,
          completedAt: d2025.add(const Duration(minutes: 45)),
          durationSeconds: 2700,
          totalVolumeKg: 1000.0,
          status: 'COMPLETED',
          updatedAt: d2025,
        ),
        WorkoutSessionModel(
          id: 'sess-2026',
          sessionTitle: 'Recent Back Day',
          startedAt: d2026,
          completedAt: d2026.add(const Duration(minutes: 45)),
          durationSeconds: 2700,
          totalVolumeKg: 1200.0,
          status: 'COMPLETED',
          updatedAt: d2026,
        ),
        WorkoutSessionModel(
          id: 'sess-abandoned',
          sessionTitle: 'Abandoned Day',
          startedAt: now,
          totalVolumeKg: 5000.0,
          status: 'ABANDONED',
          updatedAt: now,
        ),
        WorkoutSessionModel(
          id: 'sess-deleted',
          sessionTitle: 'Deleted Day',
          startedAt: now,
          totalVolumeKg: 5000.0,
          status: 'COMPLETED',
          updatedAt: now,
          deletedAt: now,
        ),
      ];

      final sets = [
        WorkoutSetModel(
          id: 'set-valid-1',
          sessionId: 'sess-2025',
          exerciseId: 'LAT_PULLDOWN',
          setNumber: 1,
          setType: 'NORMAL',
          weightKg: 60.0,
          reps: 10,
          rpe: 8.0,
          estimated1rm: 80.0,
          completedAt: d2025,
          updatedAt: d2025,
        ),
        WorkoutSetModel(
          id: 'set-valid-2',
          sessionId: 'sess-2026',
          exerciseId: 'LAT_PULLDOWN',
          setNumber: 1,
          setType: 'NORMAL',
          weightKg: 70.0,
          reps: 8,
          rpe: 8.0,
          estimated1rm: 88.0,
          completedAt: d2026,
          updatedAt: d2026,
        ),
        WorkoutSetModel(
          id: 'set-abandoned',
          sessionId: 'sess-abandoned',
          exerciseId: 'LAT_PULLDOWN',
          setNumber: 1,
          setType: 'NORMAL',
          weightKg: 200.0,
          reps: 10,
          rpe: 9.0,
          estimated1rm: 266.0,
          completedAt: now,
          updatedAt: now,
        ),
        WorkoutSetModel(
          id: 'set-deleted',
          sessionId: 'sess-deleted',
          exerciseId: 'LAT_PULLDOWN',
          setNumber: 1,
          setType: 'NORMAL',
          weightKg: 220.0,
          reps: 10,
          rpe: 9.0,
          estimated1rm: 293.0,
          completedAt: now,
          updatedAt: now,
        ),
      ];

      final summary = AiAnalyticsRepository.aggregateAnalyticsFromData(
        sessions: sessions,
        sets: sets,
        exerciseByIdOrCode: exercises,
        periodDays: 365,
        now: now,
      );

      expect(summary.totalVolumeKg, 2200.0);
      expect(summary.totalWorkingSets, 2);
      expect(summary.weeklyVolume.length, 2);
      expect(
        summary.weeklyVolume.first.weekLabel,
        isNot(equals(summary.weeklyVolume.last.weekLabel)),
      );
      expect(summary.personalRecords.length, 1);
      expect(summary.personalRecords.first.best1rmKg, 88.0);
      expect(summary.pullPushRatio, greaterThan(0.0));
      // ABANDONED & deleted sessions at `now` must not count toward streak (most recent COMPLETED is 5 days ago)
      expect(summary.streakDays, 0);
    });

    test('prevents double scaling on all 8 base_mannequin presets', () {
      expect(BodyAvatarPreset.values.length, 8);
      expect(BodyAvatarPreset.forGender('MALE').length, 4);
      expect(BodyAvatarPreset.forGender('FEMALE').length, 4);

      for (final preset in BodyAvatarPreset.values) {
        final baseScale = Muscle3DViewerWidget.effectiveScaleFor(
          preset,
          preset.baseMannequinAssetPath,
        );
        expect(baseScale.x, 1.0);
        expect(baseScale.y, 1.0);
        expect(baseScale.z, 1.0);
      }

      final femaleExercise = Muscle3DViewerWidget.effectiveScaleFor(
        BodyAvatarPreset.femaleFit,
        'assets/3d_bundled/barbell_bench_press.glb',
      );
      expect(femaleExercise.x, BodyAvatarPreset.femaleFit.scaleX);
      expect(femaleExercise.y, BodyAvatarPreset.femaleFit.scaleY);
      expect(femaleExercise.z, BodyAvatarPreset.femaleFit.scaleZ);
    });

    test('deduplicates duplicate exercise codes and prefers server UUID with non-stale URL', () {
      const remoteMockRow = ExerciseModel(
        id: 'ex-custom_remote_exercise',
        code: 'CUSTOM_REMOTE_EXERCISE',
        nameVi: 'Bài tập mở rộng từ server',
        equipmentType: 'CABLE',
        model3dGlbUrl: 'assets/3d_bundled/custom_remote_exercise.glb',
        assetChecksum: 'old-sha',
        primaryMuscles: [MuscleMaterialIds.chest],
      );
      const remoteServerRow = ExerciseModel(
        id: '11111111-2222-4333-8444-555555555555',
        code: 'custom_remote_exercise',
        nameVi: 'Bài tập mở rộng từ server',
        equipmentType: 'CABLE',
        model3dGlbUrl:
            'https://vigorai-production.up.railway.app/api/v1/exercises/CUSTOM_REMOTE_EXERCISE/glb',
        assetChecksum: 'new-sha',
        primaryMuscles: [MuscleMaterialIds.chest],
      );
      const benchMock = ExerciseModel(
        id: 'ex-barbell_bench_press',
        code: 'BARBELL_BENCH_PRESS',
        nameVi: 'Đẩy ngực ngang với tạ đòn',
        equipmentType: 'BARBELL',
        model3dGlbUrl: 'assets/3d_bundled/clips/barbell_bench_press.glb',
        assetChecksum: 'bench-sha',
        primaryMuscles: [MuscleMaterialIds.chest],
      );
      const benchServer = ExerciseModel(
        id: 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',
        code: 'BARBELL_BENCH_PRESS',
        nameVi: 'Đẩy ngực ngang với tạ đòn',
        equipmentType: 'BARBELL',
        model3dGlbUrl: 'assets/3d_bundled/clips/barbell_bench_press.glb',
        assetChecksum: 'bench-sha',
        primaryMuscles: [MuscleMaterialIds.chest],
      );

      final deduped = ExerciseRepository.deduplicateByCode<ExerciseModel>(
        const [remoteMockRow, remoteServerRow, benchMock, benchServer],
        idOf: (e) => e.id,
        codeOf: (e) => e.code,
        urlOf: (e) => e.model3dGlbUrl,
      );

      expect(deduped.length, 2);
      final customEx = deduped.firstWhere(
        (e) => e.code.toUpperCase() == 'CUSTOM_REMOTE_EXERCISE',
      );
      expect(customEx.id, remoteServerRow.id);
      expect(customEx.model3dGlbUrl, remoteServerRow.model3dGlbUrl);

      final bench = deduped.firstWhere(
        (e) => e.code.toUpperCase() == 'BARBELL_BENCH_PRESS',
      );
      expect(bench.id, benchServer.id);
    });
  });

  group('ExerciseRepository — SQLite Self-Healing & Offline-to-Online Transition (Note.md Section 3)', () {
    test('self-heals duplicate code rows in SQLite without Bad state: Too many elements', () async {
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);
      final dio = Dio(BaseOptions(baseUrl: 'https://test.local'));
      final repo = ExerciseRepository(db, dio, useMockApi: false);

      // Seed duplicate rows with old ex-* IDs and newer server UUIDs
      await db.batch((b) {
        b.insert(
          db.exercisesTable,
          ExercisesTableCompanion.insert(
            id: 'ex-custom_remote_exercise',
            code: 'CUSTOM_REMOTE_EXERCISE',
            nameVi: 'Bài tập mở rộng từ server',
            equipmentType: 'CABLE',
            model3dGlbUrl: 'assets/3d_bundled/custom_remote_exercise.glb',
            assetChecksum: 'stale-sha',
            primaryMusclesJson: '["Mat_Muscle_Chest"]',
          ),
        );
        b.insert(
          db.exercisesTable,
          ExercisesTableCompanion.insert(
            id: '22222222-2222-4222-8222-222222222222',
            code: 'CUSTOM_REMOTE_EXERCISE',
            nameVi: 'Bài tập mở rộng từ server',
            equipmentType: 'CABLE',
            model3dGlbUrl:
                'https://vigorai-production.up.railway.app/api/v1/exercises/CUSTOM_REMOTE_EXERCISE/glb',
            assetChecksum: 'real-sha',
            primaryMusclesJson: '["Mat_Muscle_Chest"]',
          ),
        );
        b.insert(
          db.exercisesTable,
          ExercisesTableCompanion.insert(
            id: 'ex-barbell_bench_press',
            code: 'BARBELL_BENCH_PRESS',
            nameVi: 'Đẩy ngực ngang với tạ đòn',
            equipmentType: 'BARBELL',
            model3dGlbUrl: 'assets/3d_bundled/clips/barbell_bench_press.glb',
            assetChecksum: 'bench-sha',
            primaryMusclesJson: '["Mat_Muscle_Chest"]',
          ),
        );
        b.insert(
          db.exercisesTable,
          ExercisesTableCompanion.insert(
            id: '11111111-1111-4111-8111-111111111111',
            code: 'BARBELL_BENCH_PRESS',
            nameVi: 'Đẩy ngực ngang với tạ đòn',
            equipmentType: 'BARBELL',
            model3dGlbUrl: 'assets/3d_bundled/clips/barbell_bench_press.glb',
            assetChecksum: 'bench-sha',
            primaryMusclesJson: '["Mat_Muscle_Chest"]',
          ),
        );
      });

      final customEx = await repo.getExerciseByCode('CUSTOM_REMOTE_EXERCISE');
      expect(customEx, isNotNull);
      expect(customEx!.id, '22222222-2222-4222-8222-222222222222');
      expect(customEx.model3dGlbUrl, startsWith('https://'));

      final afterCustom = await (db.select(db.exercisesTable)
            ..where((t) => t.code.equals('CUSTOM_REMOTE_EXERCISE')))
          .get();
      expect(afterCustom.length, 1);

      // Simulate offline so loadExercises cleans remaining duplicate in SQLite and falls back cleanly
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) => handler.reject(
            DioException.connectionError(
              requestOptions: options,
              reason: 'offline',
            ),
          ),
        ),
      );
      final loaded = await repo.loadExercises();
      expect(loaded.length, 2);

      final benchRows = await (db.select(db.exercisesTable)
            ..where((t) => t.code.equals('BARBELL_BENCH_PRESS')))
          .get();
      expect(benchRows.length, 1);
      expect(benchRows.single.id, '11111111-1111-4111-8111-111111111111');
    });

    test('transitions cleanly from offline mock seed (ex-*) to live server UUIDs without duplicates', () async {
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);

      var online = false;
      final dio = Dio(BaseOptions(baseUrl: 'https://test.local'));
      final rawMock = jsonDecode(
        await rootBundle.loadString('assets/mock_json/mock_m2_exercises.json'),
      ) as Map<String, dynamic>;
      final mockItems =
          (rawMock['exercises'] as List).cast<Map<String, dynamic>>();

      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            if (!online) {
              handler.reject(
                DioException.connectionError(
                  requestOptions: options,
                  reason: 'airplane mode',
                ),
              );
              return;
            }
            final serverItems = mockItems
                .map(
                  (e) => <String, dynamic>{
                    ...e,
                    'id': 'uuid-${(e['code'] as String).toLowerCase()}',
                  },
                )
                .toList();
            handler.resolve(
              Response<Map<String, dynamic>>(
                requestOptions: options,
                statusCode: 200,
                data: {'items': serverItems},
              ),
            );
          },
        ),
      );

      final repo = ExerciseRepository(db, dio, useMockApi: false);

      // 1. First open offline -> seeds 39 ex-* mock rows cleanly
      final offlineExercises = await repo.loadExercises();
      expect(offlineExercises.length, mockItems.length);
      final offlineDbRows = await db.select(db.exercisesTable).get();
      expect(offlineDbRows.length, mockItems.length);
      expect(offlineDbRows.every((r) => r.id.startsWith('ex-')), isTrue);

      // 2. Network comes back -> loadExercises refreshes from /api/v1/exercises and replaces ex-* with UUIDs
      online = true;
      final onlineExercises = await repo.loadExercises();
      expect(onlineExercises.length, mockItems.length);

      final onlineDbRows = await db.select(db.exercisesTable).get();
      expect(onlineDbRows.length, mockItems.length);
      expect(onlineDbRows.every((r) => r.id.startsWith('uuid-')), isTrue);

      // 3. Opening 5 distinct exercises (bundled + cloud) succeeds cleanly
      for (final code in const [
        'BARBELL_BENCH_PRESS',
        'BARBELL_SQUAT',
        'PUSH_UP',
        'INCLINE_DUMBBELL_PRESS',
        'LAT_PULLDOWN',
      ]) {
        final ex = await repo.getExerciseByCode(code);
        expect(ex, isNotNull);
        expect(ex!.id, 'uuid-${code.toLowerCase()}');
      }
    });
  });

  group('SmartRoutineGenerator, 5 Pro Programs & 4-Part 3D Coaching Guide', () {
    test('adapts equipment by TrainingLocation, Somatotype, Duration & 5 Pro Programs cleanly', () async {
      final rawMock = jsonDecode(
        await rootBundle.loadString('assets/mock_json/mock_m2_exercises.json'),
      ) as Map<String, dynamic>;
      final allExercises = ((rawMock['exercises'] as List)
              .cast<Map<String, dynamic>>())
          .map(ExerciseModel.fromJson)
          .toList();
      final byCode = {for (final e in allExercises) e.code.toUpperCase(): e};

      // 1. Home Dumbbell location must strictly yield DUMBBELL / BODYWEIGHT via muscle-overlap swap
      final homeDbProfile = const UserFitnessProfile(
        trainingLocation: TrainingLocation.homeDumbbell,
        somatotype: Somatotype.ectomorph,
        sessionDurationMin: 30,
        sessionsPerWeek: 3,
        weeklyDays: [1, 3, 5],
        selectedProgram: ProgramChoiceType.aiCustom,
      );
      final homePlan = SmartRoutineGenerator.generatePlan(
        profile: homeDbProfile,
        allExercises: allExercises,
      );
      expect(homePlan.length, 3);
      for (final routine in homePlan) {
        expect(routine.exercises.length, lessThanOrEqualTo(4));
        for (final item in routine.exercises) {
          final ex = byCode[item.exerciseCode]!;
          expect(
            ex.equipmentType == 'DUMBBELL' || ex.equipmentType == 'BODYWEIGHT',
            isTrue,
            reason: '${ex.code} (${ex.equipmentType}) leaked into homeDumbbell plan',
          );
          if (item.exerciseCode != 'PLANK') {
            expect(item.targetRepMin, 6);
            expect(item.targetRepMax, 10);
          }
        }
      }

      // 2. Bodyweight-only location keeps BODYWEIGHT/LUNGE & raises reps to 12-20
      final bwProfile = const UserFitnessProfile(
        trainingLocation: TrainingLocation.bodyweightOnly,
        somatotype: Somatotype.endomorph,
        sessionDurationMin: 55,
      );
      final bwPlan = SmartRoutineGenerator.generatePlan(
        profile: bwProfile,
        allExercises: allExercises,
      );
      for (final routine in bwPlan) {
        for (final item in routine.exercises) {
          final ex = byCode[item.exerciseCode]!;
          expect(
            ex.equipmentType == 'BODYWEIGHT' || item.exerciseCode == 'WALKING_LUNGE',
            isTrue,
          );
          expect(item.targetRepMin, greaterThanOrEqualTo(12));
        }
      }

      // 3. All 5 Pro Athlete programs produce non-empty valid exercises & persist in Drift SQLite
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);
      final dio = Dio();
      final exRepo = ExerciseRepository(db, dio, useMockApi: true);
      final workoutRepo = WorkoutRepository(db, dio, exRepo);

      for (final catalog in SmartRoutineGenerator.proProgramsCatalog) {
        final plan = SmartRoutineGenerator.generatePlan(
          profile: UserFitnessProfile(
            selectedProgram: catalog.type,
            trainingLocation: TrainingLocation.fullGym,
            sessionDurationMin: 80,
            experienceLevel: ExperienceLevel.advanced,
          ),
          allExercises: allExercises,
        );
        expect(plan, isNotEmpty);
        await workoutRepo.applyGeneratedPlan(plan);
      }

      final loadedRoutines = await workoutRepo.loadRoutines();
      expect(
        loadedRoutines.where((r) => r.id.startsWith('ai-plan-')).length,
        greaterThanOrEqualTo(3),
      );
      expect(WorkoutRepository.pickTodayRoutine(loadedRoutines), isNotNull);
    });

    test('provides complete 4-part Vietnamese Coaching Guide for all 100 exercises', () async {
      final rawMock = jsonDecode(
        await rootBundle.loadString('assets/mock_json/mock_m2_exercises.json'),
      ) as Map<String, dynamic>;
      final allExercises = ((rawMock['exercises'] as List)
              .cast<Map<String, dynamic>>())
          .map(ExerciseModel.fromJson)
          .toList();

      expect(allExercises.length, 100);
      final categoryCounts = <String, int>{};
      for (final ex in allExercises) {
        expect(
          ExerciseCoachingGuide.hasCuratedGuide(ex.code),
          isTrue,
          reason: '${ex.code} missing curated Coaching Guide',
        );
        final guide = ExerciseCoachingGuide.forExercise(ex);
        expect(guide.setupSteps, isNotEmpty, reason: ex.code);
        expect(guide.eccentricDetail.isNotEmpty, isTrue, reason: ex.code);
        expect(guide.isometricDetail.isNotEmpty, isTrue, reason: ex.code);
        expect(guide.concentricDetail.isNotEmpty, isTrue, reason: ex.code);
        expect(guide.mindMuscleCue.isNotEmpty, isTrue, reason: ex.code);
        expect(guide.badFormDetails, isNotEmpty, reason: ex.code);
        final cat = ExerciseRepository.categoryOf(ex);
        categoryCounts[cat] = (categoryCounts[cat] ?? 0) + 1;
      }
      expect(categoryCounts['GYM'], greaterThanOrEqualTo(50));
      expect(categoryCounts['CALISTHENICS'], greaterThanOrEqualTo(20));
      expect(categoryCounts['CARDIO'], 10);
      expect(categoryCounts['BAND'], 2);
      expect(ExerciseRepository.equipmentLabelVi('CARDIO'), 'Cardio / HIIT');
    });

    test('all 100 mock exercises bundle Hybrid clips offline and upgrade legacy SQLite rows', () async {
      final rawMock = jsonDecode(
        await rootBundle.loadString('assets/mock_json/mock_m2_exercises.json'),
      ) as Map<String, dynamic>;
      final allExercises = ((rawMock['exercises'] as List)
              .cast<Map<String, dynamic>>())
          .map(ExerciseModel.fromJson)
          .toList();

      expect(allExercises.length, 100);
      for (final ex in allExercises) {
        final expectedPath = 'assets/3d_bundled/clips/${ex.code.toLowerCase()}.glb';
        expect(ex.model3dGlbUrl, expectedPath, reason: ex.code);
        expect(ex.isBundled, isTrue, reason: ex.code);
        expect(
          ex.clips,
          containsAll(const ['Anim_GoodForm', 'Anim_BadForm']),
          reason: '${ex.code} missing required Good/Bad animation clips',
        );
        final assetBytes = await rootBundle.load(expectedPath);
        expect(assetBytes.lengthInBytes, greaterThan(1024), reason: expectedPath);
      }

      // Verify both master mannequins & Three.js viewer bundle assets load cleanly
      for (final assetPath in const [
        'assets/3d_bundled/base_mannequin.glb',
        'assets/3d_bundled/base_mannequin_female.glb',
        'assets/3d_viewer/viewer.html',
        'assets/3d_viewer/three.module.min.js',
        'assets/3d_viewer/GLTFLoader.js',
        'assets/3d_viewer/BufferGeometryUtils.js',
        'assets/3d_viewer/OrbitControls.js',
        'assets/3d_viewer/RoomEnvironment.js',
      ]) {
        final data = await rootBundle.load(assetPath);
        expect(data.lengthInBytes, greaterThan(0), reason: assetPath);
      }

      const upgradedCodes = [
        'BARBELL_BENCH_PRESS',
        'BARBELL_SQUAT',
        'PUSH_UP',
        'BARBELL_OVERHEAD_PRESS',
        'ONE_ARM_DUMBBELL_ROW',
        'GOBLET_SQUAT',
        'KETTLEBELL_SWING',
        'MACHINE_CHEST_PRESS',
        'CABLE_BICEP_CURL',
        'CLOSE_GRIP_BENCH_PRESS',
        'STANDING_CALF_RAISE',
      ];
      final byCode = {for (final ex in allExercises) ex.code.toUpperCase(): ex};

      // Simulate existing device SQLite cache still holding old base_mannequin or Railway URLs
      final db = AppDatabase.forTesting(NativeDatabase.memory());
      addTearDown(db.close);
      await db.batch((b) {
        for (final ex in allExercises) {
          final isLegacy = upgradedCodes.contains(ex.code.toUpperCase());
          b.insert(
            db.exercisesTable,
            ExercisesTableCompanion.insert(
              id: 'uuid-${ex.code.toLowerCase()}',
              code: ex.code.toUpperCase(),
              nameVi: ex.nameVi,
              equipmentType: ex.equipmentType,
              model3dGlbUrl: isLegacy
                  ? 'https://vigorai-production.up.railway.app/api/v1/exercises/${ex.code}/glb'
                  : ex.model3dGlbUrl,
              assetChecksum: isLegacy ? 'legacy-sha' : ex.assetChecksum,
              primaryMusclesJson: jsonEncode(ex.primaryMuscles),
            ),
          );
        }
      });

      final dio = Dio(BaseOptions(baseUrl: 'https://test.local'));
      final mockItems =
          (rawMock['exercises'] as List).cast<Map<String, dynamic>>();
      var remoteCalls = 0;
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (options, handler) {
            remoteCalls += 1;
            handler.resolve(
              Response<Map<String, dynamic>>(
                requestOptions: options,
                statusCode: 200,
                data: {'items': mockItems},
              ),
            );
          },
        ),
      );

      final repo = ExerciseRepository(db, dio, useMockApi: false);
      final refreshed = await repo.loadExercises();
      expect(remoteCalls, 1);
      final refreshedByCode = {
        for (final ex in refreshed) ex.code.toUpperCase(): ex,
      };
      for (final code in upgradedCodes) {
        final item = refreshedByCode[code]!;
        expect(item.model3dGlbUrl, 'assets/3d_bundled/clips/${code.toLowerCase()}.glb');
        expect(item.isBundled, isTrue);
        expect(item.assetChecksum, byCode[code]!.assetChecksum);
        expect(item.clips, containsAll(const ['Anim_GoodForm', 'Anim_BadForm']));
      }
    });
  });
}
