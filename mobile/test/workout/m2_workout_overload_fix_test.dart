// [OWNER: M2] Unit & Widget Tests for AI Overload "Áp dụng", Live 1RM Refresh, and calculateSessionVolumeKg (T-M2-16)
import 'package:dio/dio.dart';
import 'package:drift/drift.dart';
import 'package:drift/native.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/core/database/ai_cache_tables.drift.dart';
import 'package:vigorai_app/core/database/app_database.dart';
import 'package:vigorai_app/core/database/workout_tables.drift.dart';
import 'package:vigorai_app/features/ai_analytics/data/ai_analytics_repository.dart';
import 'package:vigorai_app/features/gym3d/data/exercise_repository.dart';
import 'package:vigorai_app/features/workout/data/workout_repository.dart';
import 'package:vigorai_app/features/workout/domain/workout_calculators.dart';
import 'package:vigorai_app/features/workout/presentation/live_workout_logger_screen.dart';

WorkoutSetModel _makeSet({
  required String id,
  required String setType,
  required double weightKg,
  required int reps,
}) {
  final now = DateTime.utc(2026, 12, 1, 10, 0);
  return WorkoutSetModel(
    id: id,
    sessionId: 'sess-vol',
    exerciseId: 'BARBELL_BENCH_PRESS',
    setNumber: 1,
    setType: setType,
    weightKg: weightKg,
    reps: reps,
    completedAt: now,
    updatedAt: now,
  );
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('WorkoutCalculators.calculateSessionVolumeKg', () {
    test('returns 0.0 for empty sets', () {
      expect(
        WorkoutCalculators.calculateSessionVolumeKg(const <WorkoutSetModel>[]),
        0.0,
      );
    });

    test('excludes WARMUP sets and sums NORMAL, DROPSET, SUPERSET, FAILURE', () {
      final sets = [
        _makeSet(id: 'w1', setType: 'WARMUP', weightKg: 40.0, reps: 10),
        _makeSet(id: 'w2', setType: 'warmup', weightKg: 50.0, reps: 5),
        _makeSet(id: 'n1', setType: 'NORMAL', weightKg: 80.0, reps: 8), // 640.0
        _makeSet(id: 'd1', setType: 'DROPSET', weightKg: 62.5, reps: 10), // 625.0
        _makeSet(id: 's1', setType: 'SUPERSET', weightKg: 32.25, reps: 6), // 193.5
        _makeSet(id: 'f1', setType: 'FAILURE', weightKg: 70.0, reps: 3), // 210.0
      ];

      // 640.0 + 625.0 + 193.5 + 210.0 = 1668.5
      expect(WorkoutCalculators.calculateSessionVolumeKg(sets), 1668.5);
    });

    test('returns 0.0 when only WARMUP sets are present', () {
      final sets = [
        _makeSet(id: 'w1', setType: 'WARMUP', weightKg: 20.0, reps: 12),
        _makeSet(id: 'w2', setType: 'WARMUP', weightKg: 40.0, reps: 8),
      ];
      expect(WorkoutCalculators.calculateSessionVolumeKg(sets), 0.0);
    });
  });

  group('LiveWorkoutLoggerScreen — AI Overload & Live 1RM refresh', () {
    testWidgets(
      'tapping Áp dụng updates kg/reps fields & 1RM, and typing weight/reps updates 1RM caption live',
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

        final prevDt = DateTime.utc(2026, 11, 30, 9, 0);
        await db.into(db.workoutSessionsTable).insert(
              WorkoutSessionsTableCompanion.insert(
                id: 'prev-completed-sess',
                sessionTitle: 'Previous Push',
                startedAt: prevDt,
                completedAt: Value(prevDt.add(const Duration(minutes: 45))),
                durationSeconds: const Value(2700),
                totalVolumeKg: const Value(600.0),
                status: const Value('COMPLETED'),
                updatedAt: prevDt,
              ),
            );
        await db.into(db.workoutSetsTable).insert(
              WorkoutSetsTableCompanion.insert(
                id: 'prev-set-1',
                sessionId: 'prev-completed-sess',
                exerciseId: 'BARBELL_BENCH_PRESS',
                setNumber: 1,
                setType: const Value('NORMAL'),
                weightKg: 60.0,
                reps: 10,
                rpe: const Value(7.5),
                estimated1rm: Value(
                  WorkoutCalculators.calculateEstimated1Rm(60.0, 10),
                ),
                completedAt: prevDt,
                updatedAt: prevDt,
              ),
            );

        const aiSnapshot = AiReadinessSnapshotModel(
          targetDateIso: '2026-12-01',
          modelVersion: 'test-model',
          readinessScore: 86.0,
          readinessLevel: 'READY',
          weightRecommendations: [
            WeightRecommendationModel(
              exerciseCode: 'BARBELL_BENCH_PRESS',
              action: 'INCREASE',
              recommendedWeightKg: 72.5,
              recommendedReps: '8-10',
              reason: 'Phục hồi tốt, đề xuất tăng tạ.',
            ),
          ],
          disclaimer: 'Test disclaimer',
        );

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              exerciseRepositoryProvider.overrideWithValue(exRepo),
              workoutRepositoryProvider.overrideWithValue(workoutRepo),
              aiReadinessProvider.overrideWith((ref) async => aiSnapshot),
            ],
            child: const MaterialApp(
              home: LiveWorkoutLoggerScreen(
                initialExerciseCode: 'BARBELL_BENCH_PRESS',
              ),
            ),
          ),
        );

        // Wait for async _initWorkout() to finish loading without pumpAndSettle (periodic timer is active)
        await tester.pump();
        for (var i = 0; i < 40 && find.text('Áp dụng').evaluate().isEmpty; i++) {
          await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 50)),
          );
          await tester.pump();
        }
        await tester.pump(const Duration(milliseconds: 50));

        // Initial rows pre-filled from previous performance: 60.0 kg x 10 reps (1RM = 80.0 kg)
        expect(find.text('Áp dụng'), findsOneWidget);
        expect(
          find.text('1RM ước tính (Epley/Brzycki): 80.0 kg'),
          findsNWidgets(3),
        );
        expect(
          find.descendant(
            of: find.byType(TextFormField),
            matching: find.text('60.0'),
          ),
          findsNWidgets(3),
        );
        expect(
          find.descendant(
            of: find.byType(TextFormField),
            matching: find.text('10'),
          ),
          findsNWidgets(3),
        );

        // 1. Tap AI Overload "Áp dụng" -> updates uncompleted rows to 72.5 kg & 8 reps + 1RM (90.9 kg)
        await tester.tap(find.text('Áp dụng'));
        await tester.pump();

        expect(
          find.descendant(
            of: find.byType(TextFormField),
            matching: find.text('72.5'),
          ),
          findsNWidgets(3),
        );
        expect(
          find.descendant(
            of: find.byType(TextFormField),
            matching: find.text('8'),
          ),
          findsNWidgets(3),
        );
        expect(
          find.text('1RM ước tính (Epley/Brzycki): 90.9 kg'),
          findsNWidgets(3),
        );

        // 2. Edit first row's weight and reps live -> 1RM caption updates immediately
        final weightField = find.byType(TextFormField).at(0);
        final repsField = find.byType(TextFormField).at(1);

        await tester.enterText(weightField, '100');
        await tester.pump();
        // 100.0 kg x 8 reps -> Epley 126.67, Brzycki 124.14 -> avg 125.4
        expect(
          find.text('1RM ước tính (Epley/Brzycki): 125.4 kg'),
          findsOneWidget,
        );

        await tester.enterText(repsField, '5');
        await tester.pump();
        // 100.0 kg x 5 reps -> 114.58 -> 114.6 kg
        expect(
          find.text('1RM ước tính (Epley/Brzycki): 114.6 kg'),
          findsOneWidget,
        );
        expect(
          find.descendant(of: weightField, matching: find.text('100')),
          findsOneWidget,
        );
        expect(
          find.descendant(of: repsField, matching: find.text('5')),
          findsOneWidget,
        );
      },
    );

    test('WeightRecommendationModel formats Vietnamese labels and non-weighted prescriptions cleanly', () {
      const inc = WeightRecommendationModel(
        exerciseCode: 'BARBELL_BENCH_PRESS',
        exerciseNameVi: 'Đẩy ngực ngang tạ đòn',
        action: 'INCREASE',
        recommendedWeightKg: 72.5,
        recommendedReps: '8-10',
        reason: 'r',
      );
      expect(inc.actionLabelVi, 'Tăng tạ');
      expect(inc.formatPrescriptionVi(), '72.5 kg × 8-10 reps');

      const maintInt = WeightRecommendationModel(
        exerciseCode: 'BARBELL_SQUAT',
        action: 'MAINTAIN',
        recommendedWeightKg: 70.0,
        recommendedReps: '8-12',
        reason: 'r',
      );
      expect(maintInt.actionLabelVi, 'Giữ mức');
      expect(maintInt.formatPrescriptionVi(), '70 kg × 8-12 reps');

      const bw = WeightRecommendationModel(
        exerciseCode: 'PUSH_UP',
        action: 'DELOAD',
        recommendedWeightKg: 0.0,
        recommendedReps: '12-15',
        reason: 'r',
      );
      expect(bw.actionLabelVi, 'Giảm tải');
      expect(bw.formatPrescriptionVi(), '12-15 reps');

      const plank = WeightRecommendationModel(
        exerciseCode: 'PLANK',
        action: 'INCREASE',
        recommendedWeightKg: 0.0,
        recommendedReps: '50-55s',
        reason: 'r',
      );
      expect(plank.isTimeOrDurationReps, isTrue);
      expect(plank.formatPrescriptionVi(), '50-55s');

      const cardio = WeightRecommendationModel(
        exerciseCode: 'JUMP_ROPE',
        action: 'DELOAD',
        recommendedWeightKg: 0.0,
        recommendedReps: '16 phút',
        reason: 'r',
      );
      expect(cardio.isTimeOrDurationReps, isTrue);
      expect(cardio.formatPrescriptionVi(), '16 phút');
    });

    testWidgets(
      'tapping Áp dụng skips WARMUP rows and does not overwrite weightKg with 0.0',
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

        final prevDt = DateTime.utc(2026, 11, 30, 9, 0);
        await db.into(db.workoutSessionsTable).insert(
              WorkoutSessionsTableCompanion.insert(
                id: 'prev-starter-sess',
                sessionTitle: 'Previous Push',
                startedAt: prevDt,
                completedAt: Value(prevDt.add(const Duration(minutes: 40))),
                durationSeconds: const Value(2400),
                totalVolumeKg: const Value(600.0),
                status: const Value('COMPLETED'),
                updatedAt: prevDt,
              ),
            );
        await db.into(db.workoutSetsTable).insert(
              WorkoutSetsTableCompanion.insert(
                id: 'prev-starter-set-1',
                sessionId: 'prev-starter-sess',
                exerciseId: 'BARBELL_BENCH_PRESS',
                setNumber: 1,
                setType: const Value('NORMAL'),
                weightKg: 60.0,
                reps: 10,
                rpe: const Value(7.0),
                estimated1rm: Value(
                  WorkoutCalculators.calculateEstimated1Rm(60.0, 10),
                ),
                completedAt: prevDt,
                updatedAt: prevDt,
              ),
            );

        // Starter / bodyweight recommendation with 0.0 kg
        const aiZeroSnapshot = AiReadinessSnapshotModel(
          targetDateIso: '2027-01-01',
          modelVersion: 'test-model',
          readinessScore: 76.0,
          readinessLevel: 'READY',
          weightRecommendations: [
            WeightRecommendationModel(
              exerciseCode: 'BARBELL_BENCH_PRESS',
              exerciseNameVi: 'Đẩy ngực ngang tạ đòn',
              action: 'MAINTAIN',
              recommendedWeightKg: 0.0,
              recommendedReps: '12-15',
              reason: 'Chọn mức tạ khởi điểm vừa sức.',
            ),
          ],
          disclaimer: 'Test disclaimer',
        );

        await tester.pumpWidget(
          ProviderScope(
            overrides: [
              exerciseRepositoryProvider.overrideWithValue(exRepo),
              workoutRepositoryProvider.overrideWithValue(workoutRepo),
              aiReadinessProvider.overrideWith((ref) async => aiZeroSnapshot),
            ],
            child: const MaterialApp(
              home: LiveWorkoutLoggerScreen(
                initialExerciseCode: 'BARBELL_BENCH_PRESS',
              ),
            ),
          ),
        );

        await tester.pump();
        for (var i = 0; i < 40 && find.text('Áp dụng').evaluate().isEmpty; i++) {
          await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 50)),
          );
          await tester.pump();
        }
        await tester.pump(const Duration(milliseconds: 50));

        expect(find.textContaining('AI Gợi ý (Giữ mức): 12-15 reps'), findsOneWidget);

        await tester.tap(find.text('Áp dụng'));
        await tester.pump();

        // Must preserve 60.0 kg instead of overwriting with 0.0 kg
        expect(
          find.descendant(
            of: find.byType(TextFormField),
            matching: find.text('60.0'),
          ),
          findsNWidgets(3),
        );
        expect(
          find.descendant(
            of: find.byType(TextFormField),
            matching: find.text('12'),
          ),
          findsNWidgets(3),
        );
      },
    );
  });
}
