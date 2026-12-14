// [OWNER: M2] Man hinh Thu vien Bai tap 3D Tuong tac (T-M2-03 / F07)
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/config/feature_flags.dart';
import '../../../core/database/workout_tables.drift.dart';
import '../../../core/theme/app_theme.dart';
import '../data/exercise_repository.dart';
import 'widgets/muscle_3d_viewer_widget.dart';

class Gym3DLibraryScreen extends ConsumerStatefulWidget {
  final bool embedded;

  const Gym3DLibraryScreen({super.key, this.embedded = false});

  @override
  ConsumerState<Gym3DLibraryScreen> createState() => _Gym3DLibraryScreenState();
}

class _Gym3DLibraryScreenState extends ConsumerState<Gym3DLibraryScreen> {
  String _searchQuery = '';
  String _selectedCategory = 'ALL';
  String _selectedEquipment = 'ALL';
  String _selectedMuscle = 'ALL';

  static const _categoryFilters = <String, String>{
    'ALL': 'Tất cả',
    'GYM': 'Gym',
    'CALISTHENICS': 'Calisthenics',
    'CARDIO': 'Cardio / HIIT',
    'BAND': 'Dây kháng lực',
  };

  static const _muscleFilters = <String, String>{
    'ALL': 'Tất cả cơ',
    MuscleMaterialIds.chest: 'Ngực',
    MuscleMaterialIds.backLats: 'Xô & Lưng',
    MuscleMaterialIds.traps: 'Lưng trên / Cầu vai',
    MuscleMaterialIds.shoulders: 'Vai',
    MuscleMaterialIds.biceps: 'Tay trước',
    MuscleMaterialIds.triceps: 'Tay sau',
    MuscleMaterialIds.quads: 'Đùi trước',
    MuscleMaterialIds.hamstrings: 'Đùi sau',
    MuscleMaterialIds.glutes: 'Mông',
    MuscleMaterialIds.calves: 'Bắp chân',
    MuscleMaterialIds.absCore: 'Bụng & Lõi',
  };

  static const _equipmentFilters = <String, String>{
    'ALL': 'Tất cả dụng cụ',
    'BARBELL': 'Đòn tạ',
    'DUMBBELL': 'Tạ đơn',
    'BODYWEIGHT': 'Trọng lượng cơ thể',
    'CABLE': 'Máy cáp',
    'MACHINE': 'Máy tập',
    'KETTLEBELL': 'Tạ ấm',
    'BAND': 'Dây kháng lực',
    'CARDIO': 'Cardio / HIIT',
  };

  @override
  Widget build(BuildContext context) {
    final exercisesAsync = ref.watch(exercisesListProvider);
    final avatarPreset = ref.watch(bodyAvatarPresetProvider);
    final primaryColor = Theme.of(context).colorScheme.primary;

    Widget buildAvatarMenuButton() => PopupMenuButton<BodyAvatarPreset>(
          tooltip: 'Chọn mô hình cơ thể 3D',
          initialValue: avatarPreset,
          onSelected: (preset) {
            ref.read(bodyAvatarPresetProvider.notifier).state = preset;
          },
          itemBuilder: (_) => BodyAvatarPreset.values
              .map(
                (preset) => PopupMenuItem<BodyAvatarPreset>(
                  value: preset,
                  child: Row(
                    children: [
                      Icon(
                        preset == avatarPreset
                            ? Icons.radio_button_checked
                            : Icons.radio_button_unchecked,
                        size: 18,
                        color: primaryColor,
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      Text(preset.labelVi),
                    ],
                  ),
                ),
              )
              .toList(),
          child: Chip(
            avatar: Icon(Icons.accessibility_new, size: 16, color: primaryColor),
            label: Text(
              avatarPreset.shortLabelVi,
              style: const TextStyle(fontSize: AppTypography.label),
            ),
            visualDensity: VisualDensity.compact,
          ),
        );

    final body = exercisesAsync.when(
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (err, _) => Center(
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.lg),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.error_outline,
                  size: 42, color: AppColors.warningRed),
              const SizedBox(height: AppSpacing.md),
              Text('Không thể tải kho bài tập 3D: $err'),
              const SizedBox(height: AppSpacing.md),
              FilledButton(
                onPressed: () => ref.invalidate(exercisesListProvider),
                child: const Text('Thử lại'),
              ),
            ],
          ),
        ),
      ),
      data: (allExercises) {
        final visiblePool = (!widget.embedded && FeatureFlags.isMvpClosedTesting)
            ? allExercises.where((e) => e.isBundled).toList()
            : allExercises;

        final filtered = visiblePool.where((e) {
          if (_selectedCategory != 'ALL' &&
              ExerciseRepository.categoryOf(e) != _selectedCategory) {
            return false;
          }
          if (_selectedMuscle != 'ALL') {
            final hitsMuscle = e.primaryMuscles.contains(_selectedMuscle) ||
                e.secondaryMuscles.contains(_selectedMuscle);
            if (!hitsMuscle) return false;
          }
          if (_selectedEquipment != 'ALL' &&
              e.equipmentType != _selectedEquipment) {
            return false;
          }
          if (_searchQuery.trim().isNotEmpty) {
            final q = _searchQuery.trim().toLowerCase();
            return e.nameVi.toLowerCase().contains(q) ||
                e.nameEn.toLowerCase().contains(q) ||
                e.code.toLowerCase().contains(q);
          }
          return true;
        }).toList();

        return Column(
          children: [
            if (widget.embedded)
              Padding(
                padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, AppSpacing.xs),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${filtered.length} bài tập 3D tương tác',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontWeight: FontWeight.bold,
                          fontSize: AppTypography.body,
                        ),
                      ),
                    ),
                    const SizedBox(width: AppSpacing.sm),
                    buildAvatarMenuButton(),
                  ],
                ),
              )
            else if (FeatureFlags.isMvpClosedTesting)
              Padding(
                padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.md, AppSpacing.md, AppSpacing.xs),
                child: Card(
                  color: AppColors.tintedSurface(context, primaryColor),
                  child: Padding(
                    padding: const EdgeInsets.all(AppSpacing.md),
                    child: Row(
                      children: [
                        Icon(Icons.view_in_ar, color: primaryColor),
                        const SizedBox(width: AppSpacing.sm),
                        Expanded(
                          child: Text(
                            'Đã có sẵn ${visiblePool.length} bài tập 3D — xoay 360°, Đúng/Sai & Bản đồ cơ.',
                            style: const TextStyle(fontSize: AppTypography.body),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            Padding(
              padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, AppSpacing.sm),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      decoration: const InputDecoration(
                        hintText: 'Tìm bài tập (Đẩy ngực, Squat...)',
                        prefixIcon: Icon(Icons.search),
                        isDense: true,
                      ),
                      onChanged: (v) => setState(() => _searchQuery = v),
                    ),
                  ),
                  const SizedBox(width: AppSpacing.sm),
                  PopupMenuButton<String>(
                    tooltip: 'Lọc theo dụng cụ',
                    initialValue: _selectedEquipment,
                    onSelected: (v) => setState(() => _selectedEquipment = v),
                    itemBuilder: (_) => _equipmentFilters.entries
                        .map(
                          (e) => PopupMenuItem<String>(
                            value: e.key,
                            child: Text(e.value),
                          ),
                        )
                        .toList(),
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: AppSpacing.md,
                        vertical: AppSpacing.sm,
                      ),
                      decoration: BoxDecoration(
                        color: _selectedEquipment == 'ALL'
                            ? AppColors.elevatedSurface(context)
                            : AppColors.tintedSurface(
                                context,
                                AppColors.telemetryCyan(context),
                              ),
                        borderRadius: BorderRadius.circular(AppRadius.md),
                        border: Border.all(
                          color: _selectedEquipment == 'ALL'
                              ? AppColors.subtleBorder(context)
                              : AppColors.telemetryCyan(context),
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            Icons.tune_rounded,
                            size: 16,
                            color: _selectedEquipment == 'ALL'
                                ? AppColors.secondaryText(context)
                                : AppColors.telemetryCyan(context),
                          ),
                          const SizedBox(width: AppSpacing.xs),
                          Text(
                            _selectedEquipment == 'ALL'
                                ? 'Dụng cụ'
                                : (_equipmentFilters[_selectedEquipment] ??
                                    _selectedEquipment),
                            style: const TextStyle(
                              fontSize: AppTypography.label,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
              child: Row(
                children: _categoryFilters.entries.map((entry) {
                  final selected = _selectedCategory == entry.key;
                  return Padding(
                    padding: const EdgeInsets.only(right: AppSpacing.sm),
                    child: ChoiceChip(
                      label: Text(entry.value),
                      selected: selected,
                      visualDensity: VisualDensity.compact,
                      onSelected: (_) =>
                          setState(() => _selectedCategory = entry.key),
                    ),
                  );
                }).toList(),
              ),
            ),
            const SizedBox(height: AppSpacing.sm),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
              child: Row(
                children: _muscleFilters.entries.map((entry) {
                  final selected = _selectedMuscle == entry.key;
                  return Padding(
                    padding: const EdgeInsets.only(right: AppSpacing.sm),
                    child: FilterChip(
                      label: Text(entry.value),
                      selected: selected,
                      visualDensity: VisualDensity.compact,
                      onSelected: (_) =>
                          setState(() => _selectedMuscle = entry.key),
                    ),
                  );
                }).toList(),
              ),
            ),
            const SizedBox(height: AppSpacing.xs),
            Expanded(
              child: RefreshIndicator(
                onRefresh: () async {
                  await ref
                      .read(exerciseRepositoryProvider)
                      .loadExercises(forceRefresh: true);
                  ref.invalidate(exercisesListProvider);
                },
                child: filtered.isEmpty
                    ? ListView(
                        physics: const AlwaysScrollableScrollPhysics(),
                        children: const [
                          SizedBox(height: 120),
                          Center(
                            child: Text('Không tìm thấy bài tập phù hợp.'),
                          ),
                        ],
                      )
                    : ListView.separated(
                        physics: const AlwaysScrollableScrollPhysics(),
                        padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.sm, AppSpacing.md, AppSpacing.lg),
                        itemCount: filtered.length,
                        separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.md),
                        itemBuilder: (context, index) =>
                            _Exercise3DCard(exercise: filtered[index]),
                      ),
              ),
            ),
          ],
        );
      },
    );

    if (widget.embedded) {
      return body;
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Phòng tập 3D Tương tác'),
        actions: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm, vertical: AppSpacing.sm),
            child: buildAvatarMenuButton(),
          ),
        ],
      ),
      body: body,
    );
  }
}

class _Exercise3DCard extends StatelessWidget {
  final ExerciseModel exercise;

  const _Exercise3DCard({required this.exercise});

  IconData _iconForEquipment(String type) {
    switch (type) {
      case 'BARBELL':
        return Icons.fitness_center;
      case 'DUMBBELL':
      case 'KETTLEBELL':
        return Icons.sports_gymnastics;
      case 'BODYWEIGHT':
        return Icons.accessibility_new;
      default:
        return Icons.settings_input_component;
    }
  }

  @override
  Widget build(BuildContext context) {
    final cyan = AppColors.telemetryCyan(context);
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(AppRadius.lg),
        onTap: () => context.push('/gym3d/exercise/${exercise.code}'),
        child: Padding(
          padding: const EdgeInsets.all(AppSpacing.md),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(
                  color: cyan.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(AppRadius.md),
                ),
                child: Icon(
                  _iconForEquipment(exercise.equipmentType),
                  color: cyan,
                ),
              ),
              const SizedBox(width: AppSpacing.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      exercise.nameVi,
                      style: const TextStyle(
                        fontSize: AppTypography.subtitle,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    if (exercise.nameEn.isNotEmpty)
                      Text(
                        '${exercise.nameEn} · ${exercise.equipmentType}',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    const SizedBox(height: AppSpacing.sm),
                    Wrap(
                      spacing: 6,
                      runSpacing: 4,
                      children: [
                        ...exercise.primaryMuscles.map(
                          (m) => Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: AppSpacing.sm,
                              vertical: AppSpacing.xs,
                            ),
                            decoration: BoxDecoration(
                              color: AppColors.musclePrimaryRed
                                  .withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(AppRadius.md),
                            ),
                            child: Text(
                              MuscleMaterialIds.labelVi(m).split(' (').first,
                              style: const TextStyle(
                                fontSize: AppTypography.micro,
                                fontWeight: FontWeight.w600,
                                color: AppColors.musclePrimaryRed,
                              ),
                            ),
                          ),
                        ),
                        if (exercise.hasBadFormClip)
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: AppSpacing.sm,
                              vertical: AppSpacing.xs,
                            ),
                            decoration: BoxDecoration(
                              color: AppColors.primary.withValues(alpha: 0.10),
                              borderRadius: BorderRadius.circular(AppRadius.md),
                            ),
                            child: const Text(
                              'Đúng / Sai 3D',
                              style: TextStyle(
                                fontSize: AppTypography.micro,
                                fontWeight: FontWeight.w600,
                                color: AppColors.primary,
                              ),
                            ),
                          ),
                      ],
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right),
            ],
          ),
        ),
      ),
    );
  }
}
