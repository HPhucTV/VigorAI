// [OWNER: M1] Man hinh Theo doi Buoc chan & Van dong 7 ngay (T-M1-13 / F02)
import 'dart:math' as math;

import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/database/health_tables.drift.dart';
import '../../../../core/platform/health_connect_bridge.dart';
import '../../../../core/theme/app_theme.dart';
import '../../data/health_repository.dart';

/// Hop thoai giai thich quyen Health Connect (chi doc 3 nhom du lieu) truoc khi xin quyen he thong.
Future<bool> showHealthConnectRationaleDialog(BuildContext context) async {
  final confirmed = await showDialog<bool>(
    context: context,
    builder: (dialogCtx) => VigorAdaptiveTheme(
      child: AlertDialog(
        title: const Text('Kết nối Android Health Connect'),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'VigorAI chỉ yêu cầu quyền ĐỌC (Read-only) đối với 3 nhóm dữ liệu '
                'để đồng bộ nhật ký sức khỏe tự động:',
                style: TextStyle(fontSize: AppTypography.body, height: 1.4),
              ),
              AppGaps.v16,
              const _RationaleBullet(
                icon: Icons.directions_walk_rounded,
                title: 'Số bước chân',
                detail: 'Theo dõi mục tiêu vận động và ước tính quãng đường hằng ngày.',
              ),
              AppGaps.v8,
              const _RationaleBullet(
                icon: Icons.bedtime_outlined,
                title: 'Giấc ngủ',
                detail: 'Cập nhật thời lượng nghỉ ngơi phục vụ đánh giá phục hồi cơ bắp.',
              ),
              AppGaps.v8,
              const _RationaleBullet(
                icon: Icons.local_fire_department_outlined,
                title: 'Calo vận động',
                detail: 'Hiển thị năng lượng tiêu hao ngoài buổi tập (NEAT).',
              ),
              AppGaps.v16,
              Text(
                'Ứng dụng không ghi đè dữ liệu của app khác và bạn có thể ngắt kết nối bất kỳ lúc nào trong Trung tâm Quyền riêng tư.',
                style: TextStyle(
                  fontSize: AppTypography.label,
                  color: AppColors.secondaryText(dialogCtx),
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogCtx).pop(false),
            child: const Text('Để sau'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogCtx).pop(true),
            child: const Text('Tiếp tục cấp quyền'),
          ),
        ],
      ),
    ),
  );
  return confirmed == true;
}

class _RationaleBullet extends StatelessWidget {
  final IconData icon;
  final String title;
  final String detail;

  const _RationaleBullet({
    required this.icon,
    required this.title,
    required this.detail,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: AppSizes.iconSm, color: AppColors.stepTeal),
        AppGaps.h8,
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontSize: AppTypography.body,
                  fontWeight: FontWeight.w700,
                ),
              ),
              Text(
                detail,
                style: TextStyle(
                  fontSize: AppTypography.label,
                  color: AppColors.secondaryText(context),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class StepsScreen extends ConsumerStatefulWidget {
  const StepsScreen({super.key});

  @override
  ConsumerState<StepsScreen> createState() => _StepsScreenState();
}

class _StepsScreenState extends ConsumerState<StepsScreen> {
  final TextEditingController _stepsCtrl = TextEditingController();
  final TextEditingController _distanceCtrl = TextEditingController();
  final TextEditingController _caloriesCtrl = TextEditingController();
  bool _isSavingManual = false;

  @override
  void dispose() {
    _stepsCtrl.dispose();
    _distanceCtrl.dispose();
    _caloriesCtrl.dispose();
    super.dispose();
  }

  Future<void> _handleSyncHealthConnect() async {
    final state = ref.read(healthDashboardProvider);
    final controller = ref.read(healthDashboardProvider.notifier);

    if (!state.healthConnectConnected) {
      final agreed = await showHealthConnectRationaleDialog(context);
      if (!agreed || !mounted) return;
    }

    final ok = await controller.syncHealthConnect();
    if (!mounted) return;
    final nextState = ref.read(healthDashboardProvider);
    final msg = ok
        ? 'Đã đồng bộ dữ liệu vận động từ Health Connect.'
        : (nextState.errorMessage ?? nextState.healthConnectStatusLabel);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  Future<void> _showGoalDialog(int currentGoal) async {
    var draftGoal = currentGoal.clamp(
      HealthConnectBridge.minTargetSteps,
      HealthConnectBridge.maxTargetSteps,
    );
    final saved = await showDialog<int>(
      context: context,
      builder: (dialogCtx) => VigorAdaptiveTheme(
        child: StatefulBuilder(
          builder: (ctx, setDialogState) => AlertDialog(
            title: const Text('Mục tiêu bước chân/ngày'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  '$draftGoal bước',
                  style: const TextStyle(
                    fontSize: AppTypography.headline,
                    fontWeight: FontWeight.w800,
                    color: AppColors.stepTeal,
                    fontFeatures: AppTypography.tabular,
                  ),
                ),
                AppGaps.v8,
                Slider(
                  min: HealthConnectBridge.minTargetSteps.toDouble(),
                  max: HealthConnectBridge.maxTargetSteps.toDouble(),
                  divisions: 34,
                  value: draftGoal.toDouble(),
                  activeColor: AppColors.stepTeal,
                  onChanged: (v) {
                    setDialogState(() {
                      draftGoal = ((v / 500).round() * 500).clamp(
                        HealthConnectBridge.minTargetSteps,
                        HealthConnectBridge.maxTargetSteps,
                      );
                    });
                  },
                ),
                const Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text('3.000', style: TextStyle(fontSize: AppTypography.label)),
                    Text('20.000', style: TextStyle(fontSize: AppTypography.label)),
                  ],
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(dialogCtx).pop(),
                child: const Text('Hủy'),
              ),
              FilledButton(
                onPressed: () => Navigator.of(dialogCtx).pop(draftGoal),
                child: const Text('Lưu mục tiêu'),
              ),
            ],
          ),
        ),
      ),
    );
    if (saved == null) return;
    await ref.read(healthDashboardProvider.notifier).updateTargetSteps(saved);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Đã cập nhật mục tiêu: $saved bước/ngày.')),
    );
  }

  Future<void> _saveManualSteps() async {
    final steps = int.tryParse(_stepsCtrl.text.trim());
    if (steps == null || steps < 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập số bước hợp lệ.')),
      );
      return;
    }
    final distanceRaw = _distanceCtrl.text.trim().replaceAll(',', '.');
    final distance = distanceRaw.isEmpty ? null : double.tryParse(distanceRaw);
    final caloriesRaw = _caloriesCtrl.text.trim();
    final calories = caloriesRaw.isEmpty ? null : int.tryParse(caloriesRaw);

    setState(() => _isSavingManual = true);
    try {
      await ref.read(healthDashboardProvider.notifier).logManualSteps(
            stepsCount: steps,
            distanceKm: distance,
            activeCaloriesKcal: calories,
          );
      _stepsCtrl.clear();
      _distanceCtrl.clear();
      _caloriesCtrl.clear();
      if (!mounted) return;
      FocusScope.of(context).unfocus();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Đã lưu $steps bước chân hôm nay.')),
      );
    } finally {
      if (mounted) setState(() => _isSavingManual = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(healthDashboardProvider);
    final daily = state.dailyHealth;
    final steps = daily?.stepsCount ?? 0;
    final targetSteps = (daily?.targetSteps ?? HealthConnectBridge.defaultTargetSteps)
        .clamp(HealthConnectBridge.minTargetSteps, HealthConnectBridge.maxTargetSteps);
    final progress = (steps / targetSteps).clamp(0.0, 1.0);
    final pct = (progress * 100).round();
    final distanceKm = daily?.distanceKm ?? 0.0;
    final activeKcal = daily?.activeCaloriesKcal ?? 0;
    final history = state.stepsHistory7Days;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Bước chân & Vận động'),
      ),
      body: ListView(
        padding: AppInsets.screen,
        children: [
          // 1. Vong tien do buoc chan + nguon du lieu + distance/active calories
          Card(
            child: Padding(
              padding: AppInsets.card,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Wrap(
                    alignment: WrapAlignment.spaceBetween,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: AppSpacing.sm,
                    runSpacing: AppSpacing.xs,
                    children: [
                      const Text(
                        'Vận động hôm nay',
                        style: TextStyle(
                          fontSize: AppTypography.subtitle,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Container(
                        padding: AppInsets.chip,
                        decoration: BoxDecoration(
                          color: AppColors.tintedSurface(
                            context,
                            state.stepsDataSourceLabel == 'Health Connect'
                                ? AppColors.stepTeal
                                : AppColors.slateMedium,
                          ),
                          borderRadius: AppRadius.pillAll,
                        ),
                        child: Text(
                          state.stepsDataSourceLabel,
                          style: TextStyle(
                            fontSize: AppTypography.label,
                            fontWeight: FontWeight.w700,
                            color: state.stepsDataSourceLabel == 'Health Connect'
                                ? AppColors.stepTeal
                                : AppColors.secondaryText(context),
                          ),
                        ),
                      ),
                    ],
                  ),
                  AppGaps.v16,
                  Center(
                    child: SizedBox(
                      width: 168,
                      height: 168,
                      child: Stack(
                        alignment: Alignment.center,
                        children: [
                          SizedBox(
                            width: 168,
                            height: 168,
                            child: CircularProgressIndicator(
                              value: progress,
                              strokeWidth: 12,
                              backgroundColor: AppColors.subtleSurface(context),
                              valueColor: const AlwaysStoppedAnimation<Color>(
                                AppColors.stepTeal,
                              ),
                              strokeCap: StrokeCap.round,
                            ),
                          ),
                          Padding(
                            padding: AppInsets.card,
                            child: FittedBox(
                              fit: BoxFit.scaleDown,
                              child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  const Icon(
                                    Icons.directions_walk_rounded,
                                    color: AppColors.stepTeal,
                                    size: AppSizes.iconMd,
                                  ),
                                  AppGaps.v4,
                                  Text(
                                    '$steps',
                                    style: const TextStyle(
                                      fontSize: AppTypography.display,
                                      fontWeight: FontWeight.w800,
                                      fontFeatures: AppTypography.tabular,
                                    ),
                                  ),
                                  Text(
                                    '/ $targetSteps bước ($pct%)',
                                    style: TextStyle(
                                      fontSize: AppTypography.label,
                                      color: AppColors.secondaryText(context),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  AppGaps.v16,
                  IntrinsicHeight(
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Expanded(
                          child: _StepMetricBox(
                            icon: Icons.route_outlined,
                            color: AppColors.stepTeal,
                            label: 'Quãng đường',
                            value: '${distanceKm.toStringAsFixed(2)} km',
                          ),
                        ),
                        AppGaps.h8,
                        Expanded(
                          child: _StepMetricBox(
                            icon: Icons.local_fire_department_outlined,
                            color: AppColors.calorieOrange,
                            label: 'Calo vận động',
                            value: '$activeKcal kcal',
                          ),
                        ),
                      ],
                    ),
                  ),
                  AppGaps.v16,
                  Wrap(
                    spacing: AppSpacing.sm,
                    runSpacing: AppSpacing.sm,
                    children: [
                      FilledButton.icon(
                        key: const Key('steps_sync_hc_button'),
                        onPressed: state.isSyncingHealthConnect
                            ? null
                            : _handleSyncHealthConnect,
                        icon: state.isSyncingHealthConnect
                            ? const SizedBox(
                                width: AppSpacing.md,
                                height: AppSpacing.md,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.sync_rounded),
                        label: Text(
                          state.isSyncingHealthConnect
                              ? 'Đang đồng bộ...'
                              : 'Đồng bộ Health Connect',
                        ),
                      ),
                      OutlinedButton.icon(
                        onPressed: () => _showGoalDialog(targetSteps),
                        icon: const Icon(Icons.flag_outlined),
                        label: Text('Đổi mục tiêu ($targetSteps)'),
                      ),
                    ],
                  ),
                  AppGaps.v8,
                  Text(
                    'Trạng thái: ${state.healthConnectStatusLabel}',
                    style: TextStyle(
                      fontSize: AppTypography.label,
                      color: AppColors.secondaryText(context),
                    ),
                  ),
                ],
              ),
            ),
          ),
          AppGaps.v16,

          // 2. Bieu do cot buoc chan 7 ngay
          Card(
            child: Padding(
              padding: AppInsets.card,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Biểu đồ bước chân 7 ngày gần nhất',
                    style: TextStyle(
                      fontSize: AppTypography.subtitle,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  AppGaps.v16,
                  if (history.isEmpty)
                    const SizedBox(
                      height: 120,
                      child: Center(child: Text('Chưa có dữ liệu bước chân.')),
                    )
                  else
                    SizedBox(
                      height: 192,
                      child: _Steps7DayBarChart(
                        history: history,
                        targetSteps: targetSteps,
                      ),
                    ),
                ],
              ),
            ),
          ),
          AppGaps.v16,

          // 3. Nhap tay du phong
          Card(
            child: Padding(
              padding: AppInsets.card,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Nhập hoặc cập nhật thủ công',
                    style: TextStyle(
                      fontSize: AppTypography.subtitle,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  AppGaps.v4,
                  Text(
                    'Dùng khi thiết bị chưa cài Health Connect hoặc bạn muốn bổ sung bước chân.',
                    style: TextStyle(
                      fontSize: AppTypography.label,
                      color: AppColors.secondaryText(context),
                    ),
                  ),
                  AppGaps.v16,
                  TextField(
                    key: const Key('manual_steps_input'),
                    controller: _stepsCtrl,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'Số bước chân hôm nay',
                      hintText: 'Ví dụ: 8500',
                      isDense: true,
                    ),
                  ),
                  AppGaps.v8,
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _distanceCtrl,
                          keyboardType: const TextInputType.numberWithOptions(
                            decimal: true,
                          ),
                          decoration: const InputDecoration(
                            labelText: 'Quãng đường (km)',
                            hintText: 'Tự tính nếu để trống',
                            isDense: true,
                          ),
                        ),
                      ),
                      AppGaps.h8,
                      Expanded(
                        child: TextField(
                          controller: _caloriesCtrl,
                          keyboardType: TextInputType.number,
                          decoration: const InputDecoration(
                            labelText: 'Calo (kcal)',
                            hintText: 'Tùy chọn',
                            isDense: true,
                          ),
                        ),
                      ),
                    ],
                  ),
                  AppGaps.v16,
                  FilledButton.icon(
                    onPressed: _isSavingManual ? null : _saveManualSteps,
                    icon: const Icon(Icons.save_outlined),
                    label: const Text('Lưu bước chân'),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _StepMetricBox extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String label;
  final String value;

  const _StepMetricBox({
    required this.icon,
    required this.color,
    required this.label,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: AppInsets.compact,
      decoration: BoxDecoration(
        color: AppColors.tintedSurface(context, color),
        borderRadius: AppRadius.mdAll,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Row(
            children: [
              Icon(icon, size: AppSizes.iconSm, color: color),
              AppGaps.h4,
              Expanded(
                child: Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: AppTypography.label,
                    color: AppColors.secondaryText(context),
                  ),
                ),
              ),
            ],
          ),
          AppGaps.v4,
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              value,
              style: const TextStyle(
                fontSize: AppTypography.subtitle,
                fontWeight: FontWeight.w800,
                fontFeatures: AppTypography.tabular,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _Steps7DayBarChart extends StatelessWidget {
  final List<DailyHealthModel> history;
  final int targetSteps;

  const _Steps7DayBarChart({
    required this.history,
    required this.targetSteps,
  });

  @override
  Widget build(BuildContext context) {
    var maxSteps = targetSteps.toDouble();
    for (final item in history) {
      maxSteps = math.max(maxSteps, item.stepsCount.toDouble());
    }
    final chartMaxY = math.max(4000.0, (maxSteps * 1.15).ceilToDouble());

    return BarChart(
      BarChartData(
        maxY: chartMaxY,
        minY: 0,
        borderData: FlBorderData(show: false),
        gridData: const FlGridData(show: true, drawVerticalLine: false),
        extraLinesData: ExtraLinesData(
          horizontalLines: [
            HorizontalLine(
              y: targetSteps.toDouble(),
              color: AppColors.stepTeal.withValues(alpha: 0.7),
              strokeWidth: 1.5,
              dashArray: [6, 4],
            ),
          ],
        ),
        titlesData: FlTitlesData(
          topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
          rightTitles:
              const AxisTitles(sideTitles: SideTitles(showTitles: false)),
          leftTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 40,
              getTitlesWidget: (value, meta) {
                if (value == 0) return const SizedBox.shrink();
                final label = '${(value / 1000).toStringAsFixed(0)}k';
                return Text(
                  label,
                  style: const TextStyle(fontSize: AppTypography.micro),
                );
              },
            ),
          ),
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 24,
              getTitlesWidget: (value, meta) {
                final idx = value.toInt();
                if (idx < 0 || idx >= history.length) {
                  return const SizedBox.shrink();
                }
                final iso = history[idx].logDateIso;
                final short = iso.length >= 10 ? iso.substring(5) : iso;
                return Padding(
                  padding: const EdgeInsets.only(top: AppSpacing.sm),
                  child: Text(
                    short,
                    style: const TextStyle(fontSize: AppTypography.micro),
                  ),
                );
              },
            ),
          ),
        ),
        barGroups: [
          for (var i = 0; i < history.length; i++)
            BarChartGroupData(
              x: i,
              barRods: [
                BarChartRodData(
                  toY: history[i].stepsCount.toDouble(),
                  width: AppSpacing.md,
                  borderRadius: AppRadius.smAll,
                  color: history[i].stepsCount >= targetSteps
                      ? AppColors.muscleRecoveredGreen
                      : AppColors.stepTeal,
                ),
              ],
            ),
        ],
      ),
    );
  }
}
