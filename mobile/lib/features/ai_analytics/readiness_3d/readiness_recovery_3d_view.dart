// [OWNER: M2] Man hinh AI Readiness Dashboard, Ban do Phuc hoi Co bap 3D & Goi y Tai trong (T-M2-10 / F20, F21, F23)
import 'dart:async';
import 'dart:io' show Platform;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/database/ai_cache_tables.drift.dart';
import '../../../core/database/workout_tables.drift.dart';
import '../../../core/theme/app_theme.dart';
import '../../gym3d/data/exercise_repository.dart';
import '../../gym3d/presentation/widgets/muscle_3d_viewer_widget.dart';
import '../data/ai_analytics_repository.dart';

class ReadinessRecovery3DView extends ConsumerStatefulWidget {
  final bool isActive;

  const ReadinessRecovery3DView({super.key, this.isActive = true});

  @override
  ConsumerState<ReadinessRecovery3DView> createState() =>
      _ReadinessRecovery3DViewState();
}

class _ReadinessRecovery3DViewState
    extends ConsumerState<ReadinessRecovery3DView> {
  CameraPreset3D _cameraPreset = CameraPreset3D.front;
  String? _selectedMuscleId;
  bool _mountWebView = false;
  Timer? _deferTimer;

  bool get _isFlutterTest =>
      !kIsWeb && Platform.environment.containsKey('FLUTTER_TEST');

  @override
  void initState() {
    super.initState();
    _syncWebViewMount(widget.isActive);
  }

  @override
  void didUpdateWidget(covariant ReadinessRecovery3DView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.isActive != widget.isActive) {
      _syncWebViewMount(widget.isActive);
    }
  }

  @override
  void dispose() {
    _deferTimer?.cancel();
    super.dispose();
  }

  void _syncWebViewMount(bool active) {
    _deferTimer?.cancel();
    if (!active || _isFlutterTest) {
      if (_mountWebView) {
        setState(() => _mountWebView = false);
      }
      return;
    }
    _deferTimer = Timer(const Duration(milliseconds: 220), () {
      if (mounted && widget.isActive && !_mountWebView) {
        setState(() => _mountWebView = true);
      }
    });
  }

  Color _scoreColor(double score) {
    if (score >= 75.0) return AppColors.muscleRecoveredGreen;
    if (score >= 45.0) return AppColors.muscleSecondaryOrange;
    return AppColors.musclePrimaryRed;
  }

  String _readinessHeadline(double score) {
    if (score >= 75.0) return 'Sung sức — Sẵn sàng tăng tiến tải trọng';
    if (score >= 45.0) return 'Bình thường — Giữ tạ vừa & tập chuẩn kỹ thuật';
    return 'Mệt mỏi cao — Khuyến nghị nghỉ ngơi hoặc Deload';
  }

  @override
  Widget build(BuildContext context) {
    final readinessAsync = ref.watch(aiReadinessProvider);
    final avatarPreset = ref.watch(bodyAvatarPresetProvider);
    final exercises =
        ref.watch(exercisesListProvider).valueOrNull ?? const <ExerciseModel>[];
    final exerciseNameByCode = <String, String>{
      for (final ex in exercises) ex.code.toUpperCase(): ex.nameVi,
    };

    return readinessAsync.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (err, _) => Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text('Không thể tải dữ liệu AI Readiness: $err'),
              const SizedBox(height: AppSpacing.md),
              FilledButton(
                onPressed: () => ref.invalidate(aiReadinessProvider),
                child: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      ),
      data: (snapshot) => _buildContent(
        context,
        snapshot,
        avatarPreset,
        exerciseNameByCode,
      ),
    );
  }

  Widget _buildContent(
    BuildContext context,
    AiReadinessSnapshotModel snapshot,
    BodyAvatarPreset avatarPreset,
    Map<String, String> exerciseNameByCode,
  ) {
    final scoreColor = _scoreColor(snapshot.readinessScore);
    final muscleColors =
        AiAnalyticsRepository.buildRecovery3DColorsMap(snapshot.muscleFatigueMap);

    final tappedFatigue = _selectedMuscleId != null
        ? (snapshot.muscleFatigueMap[_selectedMuscleId!] ?? 0.0)
        : null;

    return RefreshIndicator(
      onRefresh: () async {
        await ref.refresh(aiReadinessProvider.future);
      },
      child: ListView(
        padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.md, AppSpacing.md, AppSpacing.lg),
        children: [
          // 1. Readiness Score Gauge Card (F20)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.md),
              child: Row(
                children: [
                  SizedBox(
                    width: AppSpacing.navClearance,
                    height: AppSpacing.navClearance,
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        CircularProgressIndicator(
                          value: (snapshot.readinessScore / 100.0).clamp(0.0, 1.0),
                          strokeWidth: 9,
                          backgroundColor: AppColors.subtleSurface(context),
                          color: scoreColor,
                        ),
                        Center(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Text(
                                snapshot.readinessScore.round().toString(),
                                style: TextStyle(
                                  fontSize: AppTypography.headline,
                                  fontWeight: FontWeight.bold,
                                  color: scoreColor,
                                ),
                              ),
                              const Text('điểm', style: TextStyle(fontSize: AppTypography.micro)),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: AppSpacing.md),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Điểm Sẵn sàng Tập luyện',
                          style: TextStyle(
                            fontSize: AppTypography.body,
                            color: AppColors.secondaryText(context),
                          ),
                        ),
                        const SizedBox(height: AppSpacing.xs),
                        Text(
                          _readinessHeadline(snapshot.readinessScore),
                          style: TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: AppTypography.subtitle,
                            color: scoreColor,
                          ),
                        ),
                        const SizedBox(height: AppSpacing.xs),
                        Text(
                          'Ngày ${snapshot.targetDateIso}',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: AppSpacing.sm),

          // 2. AI Insights
          if (snapshot.insights.isNotEmpty)
            Card(
              color: AppColors.subtleSurface(context),
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(
                          Icons.monitor_heart_rounded,
                          color: AppColors.telemetryCyan(context),
                          size: 18,
                        ),
                        const SizedBox(width: AppSpacing.sm),
                        const Expanded(
                          child: Text(
                            'Phân tích từ AI Sinh lý & Tập luyện',
                            style: TextStyle(fontWeight: FontWeight.bold),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: AppSpacing.sm),
                    ...snapshot.insights.map(
                      (line) => Padding(
                        padding: const EdgeInsets.symmetric(vertical: AppSpacing.xs),
                        child: Text('• $line', style: const TextStyle(fontSize: AppTypography.body)),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: AppSpacing.md),

          // 3. 3D Muscle Recovery Map (F23) with Floating Camera HUD
          const Text(
            'Bản đồ Phục hồi Cơ bắp 3D (Chạm vào từng bó cơ)',
            style: TextStyle(fontWeight: FontWeight.w700, fontSize: AppTypography.subtitle),
          ),
          const SizedBox(height: AppSpacing.sm),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: BodyAvatarPreset.values.map((preset) {
                return Padding(
                  padding: const EdgeInsets.only(right: AppSpacing.sm),
                  child: ChoiceChip(
                    label: Text(
                      preset.shortLabelVi,
                      style: const TextStyle(fontSize: AppTypography.label),
                    ),
                    selected: avatarPreset == preset,
                    visualDensity: VisualDensity.compact,
                    onSelected: (_) {
                      ref.read(bodyAvatarPresetProvider.notifier).state =
                          preset;
                    },
                  ),
                );
              }).toList(),
            ),
          ),
          const SizedBox(height: AppSpacing.sm),
          ClipRRect(
            borderRadius: BorderRadius.circular(AppRadius.lg),
            child: Stack(
              children: [
                if (_mountWebView)
                  Muscle3DViewerWidget(
                    glbAssetOrUrl: avatarPreset.baseMannequinAssetPath,
                    muscleColorsMap: muscleColors,
                    cameraPreset: _cameraPreset,
                    avatarPreset: avatarPreset,
                    isPlaying: false,
                    height: 330,
                    onMuscleTap: (matId) {
                      setState(() => _selectedMuscleId = matId);
                    },
                  )
                else
                  Container(
                    height: 330,
                    decoration: const BoxDecoration(
                      gradient: RadialGradient(
                        colors: [
                          AppColors.stageGradientTop,
                          AppColors.stageGradientBottom,
                        ],
                        radius: 0.9,
                      ),
                    ),
                    child: Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.accessibility_new_rounded,
                            size: 52,
                            color: AppColors.volt.withValues(alpha: 0.85),
                          ),
                          const SizedBox(height: AppSpacing.sm),
                          Text(
                            _isFlutterTest
                                ? 'Mô hình Phục hồi Cơ bắp 3D'
                                : 'Đang chuẩn bị mô hình 3D...',
                            style: const TextStyle(
                              color: Colors.white70,
                              fontSize: AppTypography.body,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                Positioned(
                  left: 12,
                  right: 12,
                  bottom: 12,
                  child: Row(
                    children: [
                      _CamBtn(
                        label: 'Trước',
                        selected: _cameraPreset == CameraPreset3D.front,
                        onTap: () =>
                            setState(() => _cameraPreset = CameraPreset3D.front),
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      _CamBtn(
                        label: 'Ngang',
                        selected: _cameraPreset == CameraPreset3D.side,
                        onTap: () =>
                            setState(() => _cameraPreset = CameraPreset3D.side),
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      _CamBtn(
                        label: 'Sau',
                        selected: _cameraPreset == CameraPreset3D.back,
                        onTap: () =>
                            setState(() => _cameraPreset = CameraPreset3D.back),
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      _CamBtn(
                        label: 'Trên',
                        selected: _cameraPreset == CameraPreset3D.top,
                        onTap: () =>
                            setState(() => _cameraPreset = CameraPreset3D.top),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppSpacing.sm),
          const Wrap(
            spacing: 10,
            runSpacing: 4,
            children: [
              _RecoveryLegend(
                color: AppColors.muscleRecoveredGreen,
                label: '75–100% Hồi phục (Sẵn sàng)',
              ),
              _RecoveryLegend(
                color: AppColors.muscleSecondaryOrange,
                label: '35–74% Đang phục hồi',
              ),
              _RecoveryLegend(
                color: AppColors.musclePrimaryRed,
                label: '0–34% Đang mỏi cao',
              ),
            ],
          ),
          if (_selectedMuscleId != null && tappedFatigue != null) ...[
            const SizedBox(height: AppSpacing.sm),
            _buildMuscleTapPopup(
              _selectedMuscleId!,
              tappedFatigue,
            ),
          ],
          const SizedBox(height: AppSpacing.md),

          // 4. Smart Overload & Deload Recommendations (F21)
          const Text(
            'Đề xuất Mức tạ & Cảnh báo Quá tải',
            style: TextStyle(fontWeight: FontWeight.bold, fontSize: AppTypography.subtitle),
          ),
          const SizedBox(height: AppSpacing.sm),
          if (snapshot.weightRecommendations.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(AppSpacing.md),
                child: Text(
                  'Hãy hoàn thành 1–2 buổi tập để AI đề xuất tăng tiến tải trọng cho từng bài.',
                ),
              ),
            )
          else
            ...snapshot.weightRecommendations.map((rec) {
              final isDeload = rec.action == 'DELOAD';
              final isIncrease = rec.action == 'INCREASE';
              final displayName = (rec.exerciseNameVi?.trim().isNotEmpty ?? false)
                  ? rec.exerciseNameVi!
                  : (exerciseNameByCode[rec.exerciseCode.toUpperCase()] ??
                      rec.exerciseCode);
              return Card(
                color: isDeload
                    ? AppColors.tintedSurface(context, AppColors.warningRed)
                    : isIncrease
                        ? AppColors.tintedSurface(
                            context,
                            AppColors.muscleRecoveredGreen,
                          )
                        : null,
                margin: const EdgeInsets.only(bottom: AppSpacing.sm),
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: (isDeload
                            ? AppColors.warningRed
                            : isIncrease
                                ? AppColors.muscleRecoveredGreen
                                : AppColors.primary)
                        .withValues(alpha: 0.14),
                    child: Icon(
                      isDeload
                          ? Icons.warning_amber_rounded
                          : isIncrease
                              ? Icons.trending_up
                              : Icons.balance,
                      color: isDeload
                          ? AppColors.warningRed
                          : isIncrease
                              ? AppColors.muscleRecoveredGreen
                              : AppColors.primary,
                    ),
                  ),
                  title: Text(
                    '$displayName · ${rec.actionLabelVi}',
                    style: const TextStyle(
                      fontWeight: FontWeight.bold,
                      fontSize: AppTypography.body,
                    ),
                  ),
                  subtitle: Text(
                    'Đề xuất: ${rec.formatPrescriptionVi()}\n${rec.reason}',
                  ),
                  trailing: TextButton(
                    onPressed: () => context
                        .push('/workout/live?exerciseCode=${rec.exerciseCode}'),
                    child: const Text('Tập'),
                  ),
                ),
              );
            }),
          const SizedBox(height: AppSpacing.sm),
          Card(
            color: AppColors.tintedSurface(context, AppColors.calorieOrange),
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.md),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(
                    Icons.health_and_safety_outlined,
                    color: AppColors.calorieOrange,
                    size: 20,
                  ),
                  const SizedBox(width: AppSpacing.sm),
                  Expanded(
                    child: Text(
                      snapshot.disclaimer,
                      style: const TextStyle(fontSize: AppTypography.label),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMuscleTapPopup(String matId, double fatigue) {
    final recoveryPct = ((1.0 - fatigue) * 100.0).round().clamp(0, 100);
    final etaHours =
        AiAnalyticsRepository.estimatedHoursToFullRecovery(matId, fatigue);
    final color = AiAnalyticsRepository.recoveryColorForFatigue(fatigue);

    return Card(
      color: color.withValues(alpha: 0.12),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.md),
        side: BorderSide(color: color),
      ),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: color,
          child: Text(
            '$recoveryPct%',
            style: const TextStyle(
              color: Colors.white,
              fontSize: AppTypography.label,
              fontWeight: FontWeight.bold,
            ),
          ),
        ),
        title: Text(
          MuscleMaterialIds.labelVi(matId),
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Text(
          '${AiAnalyticsRepository.recoveryStatusLabel(fatigue)}\n'
          '${etaHours == 0 ? "Đã hồi phục hoàn toàn" : "Dự kiến đạt 100% sau ~$etaHours giờ"}',
        ),
        trailing: IconButton(
          icon: const Icon(Icons.close, size: 18),
          onPressed: () => setState(() => _selectedMuscleId = null),
        ),
      ),
    );
  }
}

class _CamBtn extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _CamBtn({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: InkWell(
        borderRadius: BorderRadius.circular(AppRadius.pill),
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: AppSpacing.sm),
          decoration: BoxDecoration(
            color: selected
                ? AppColors.volt
                : Colors.black.withValues(alpha: 0.65),
            borderRadius: BorderRadius.circular(AppRadius.pill),
            border: Border.all(
              color: selected
                  ? AppColors.volt
                  : Colors.white.withValues(alpha: 0.16),
            ),
          ),
          alignment: Alignment.center,
          child: Text(
            label,
            style: TextStyle(
              fontSize: AppTypography.label,
              fontWeight: selected ? FontWeight.w800 : FontWeight.w600,
              color: selected ? AppColors.darkScaffold : Colors.white,
            ),
          ),
        ),
      ),
    );
  }
}

class _RecoveryLegend extends StatelessWidget {
  final Color color;
  final String label;

  const _RecoveryLegend({required this.color, required this.label});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 10,
          height: 10,
          decoration: BoxDecoration(color: color, shape: BoxShape.circle),
        ),
        const SizedBox(width: AppSpacing.xs),
        Text(label, style: const TextStyle(fontSize: AppTypography.micro)),
      ],
    );
  }
}
