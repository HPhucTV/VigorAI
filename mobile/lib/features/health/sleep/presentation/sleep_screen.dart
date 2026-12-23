// [OWNER: M1] Man hinh Theo doi Giac ngu 7 ngay (T-M1-09 / F05)
import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/config/feature_flags.dart';
import '../../../../core/database/health_tables.drift.dart';
import '../../../../core/theme/app_theme.dart';
import '../../data/health_repository.dart';
import '../../steps/presentation/steps_screen.dart';

class SleepScreen extends ConsumerStatefulWidget {
  const SleepScreen({super.key});

  @override
  ConsumerState<SleepScreen> createState() => _SleepScreenState();
}

class _SleepScreenState extends ConsumerState<SleepScreen> {
  TimeOfDay _bedTime = const TimeOfDay(hour: 23, minute: 0);
  TimeOfDay _wakeTime = const TimeOfDay(hour: 6, minute: 30);
  int _qualityStars = 4;

  double _computeDurationHours() {
    final bedMin = _bedTime.hour * 60 + _bedTime.minute;
    var wakeMin = _wakeTime.hour * 60 + _wakeTime.minute;
    if (wakeMin <= bedMin) {
      wakeMin += 24 * 60;
    }
    return (((wakeMin - bedMin) / 60.0) * 10).round() / 10.0;
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(healthDashboardProvider);
    final controller = ref.read(healthDashboardProvider.notifier);
    final daily = state.dailyHealth;
    final history = state.sleepHistory7Days;
    final previewHours = _computeDurationHours();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Theo dõi Giấc ngủ'),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.md, AppSpacing.md, AppSpacing.lg),
        children: [
          if (daily != null)
            Card(
              child: ListTile(
                leading: CircleAvatar(
                  backgroundColor:
                      AppColors.tintedSurface(context, AppColors.sleepPurple),
                  child: const Icon(
                    Icons.bedtime_outlined,
                    color: AppColors.sleepPurple,
                  ),
                ),
                title: Wrap(
                  spacing: AppSpacing.sm,
                  runSpacing: AppSpacing.xs,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      'Giấc ngủ hôm nay: ${daily.sleepHours.toStringAsFixed(1)} giờ',
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    Container(
                      padding: AppInsets.chip,
                      decoration: BoxDecoration(
                        color: AppColors.tintedSurface(
                          context,
                          state.sleepDataSourceLabel == 'Health Connect'
                              ? AppColors.stepTeal
                              : AppColors.slateMedium,
                        ),
                        borderRadius: AppRadius.pillAll,
                      ),
                      child: Text(
                        state.sleepDataSourceLabel,
                        style: TextStyle(
                          fontSize: AppTypography.micro,
                          fontWeight: FontWeight.w700,
                          color: state.sleepDataSourceLabel == 'Health Connect'
                              ? AppColors.stepTeal
                              : AppColors.secondaryText(context),
                        ),
                      ),
                    ),
                  ],
                ),
                subtitle: Text(
                  'Trạng thái: ${DailyHealthModel.classifySleepStatus(daily.sleepHours)} · '
                  'Chất lượng: ${daily.sleepQualityScore ?? "-"}/5 sao',
                ),
              ),
            ),
          const SizedBox(height: AppSpacing.sm),

          // Nhap tay 2 cham
          Card(
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.md),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Ghi nhận giấc ngủ (2 chạm)',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: AppTypography.subtitle),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  Row(
                    children: [
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () async {
                            final picked = await showTimePicker(
                              context: context,
                              initialTime: _bedTime,
                            );
                            if (picked != null) {
                              setState(() => _bedTime = picked);
                            }
                          },
                          icon: const Icon(Icons.nights_stay_outlined),
                          label: Text('Ngủ: ${_bedTime.format(context)}'),
                        ),
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () async {
                            final picked = await showTimePicker(
                              context: context,
                              initialTime: _wakeTime,
                            );
                            if (picked != null) {
                              setState(() => _wakeTime = picked);
                            }
                          },
                          icon: const Icon(Icons.wb_sunny_outlined),
                          label: Text('Dậy: ${_wakeTime.format(context)}'),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.sm),
                  Text(
                    'Tổng thời lượng: $previewHours giờ (${DailyHealthModel.classifySleepStatus(previewHours)})',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: AppSpacing.sm),
                  Wrap(
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      const Text('Chất lượng: '),
                      ...List.generate(5, (idx) {
                        final star = idx + 1;
                        return IconButton(
                          visualDensity: VisualDensity.compact,
                          padding: EdgeInsets.zero,
                          constraints: const BoxConstraints(
                            minWidth: 36,
                            minHeight: 36,
                          ),
                          onPressed: () => setState(() => _qualityStars = star),
                          icon: Icon(
                            star <= _qualityStars
                                ? Icons.star
                                : Icons.star_border,
                            color: Colors.amber,
                          ),
                        );
                      }),
                    ],
                  ),
                  const SizedBox(height: AppSpacing.sm),
                  FilledButton(
                    onPressed: () async {
                      await controller.logSleep(
                        sleepHours: previewHours,
                        qualityScore: _qualityStars,
                      );
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(
                            content: Text(
                              'Đã lưu $previewHours giờ ngủ hôm nay.',
                            ),
                          ),
                        );
                      }
                    },
                    child: const Text('Lưu giấc ngủ hôm nay'),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: AppSpacing.md),

          // Bieu do cot 7 ngay
          Card(
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.md),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Biểu đồ Giấc ngủ 7 ngày gần nhất',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: AppTypography.subtitle),
                  ),
                  const SizedBox(height: AppSpacing.md),
                  if (history.isEmpty)
                    const SizedBox(
                      height: 120,
                      child: Center(child: Text('Chưa có dữ liệu giấc ngủ.')),
                    )
                  else
                    SizedBox(
                      height: 190,
                      child: BarChart(
                        BarChartData(
                          maxY: 11,
                          minY: 0,
                          borderData: FlBorderData(show: false),
                          gridData: const FlGridData(
                            show: true,
                            drawVerticalLine: false,
                          ),
                          titlesData: FlTitlesData(
                            topTitles: const AxisTitles(
                              sideTitles: SideTitles(showTitles: false),
                            ),
                            rightTitles: const AxisTitles(
                              sideTitles: SideTitles(showTitles: false),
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
                                  final short = iso.length >= 10
                                      ? iso.substring(5)
                                      : iso;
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
                                    toY: history[i].sleepHours,
                                    width: AppSpacing.md,
                                    borderRadius: BorderRadius.circular(AppRadius.sm),
                                    color: history[i].sleepHours < 6.5
                                        ? AppColors.warningRed
                                        : AppColors.sleepPurple,
                                  ),
                                ],
                              ),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
          if (FeatureFlags.enableHealthConnect) ...[
            const SizedBox(height: AppSpacing.md),
            Card(
              color: AppColors.subtleSurface(context),
              child: Padding(
                padding: AppInsets.card,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(
                          Icons.health_and_safety_outlined,
                          color: AppColors.stepTeal,
                        ),
                        AppGaps.h8,
                        const Expanded(
                          child: Text(
                            'Đồng bộ giấc ngủ tự động',
                            style: TextStyle(
                              fontWeight: FontWeight.w700,
                              fontSize: AppTypography.subtitle,
                            ),
                          ),
                        ),
                      ],
                    ),
                    AppGaps.v4,
                    Text(
                      '${state.healthConnectStatusLabel} · Nguồn hiện tại: ${state.sleepDataSourceLabel}',
                      style: TextStyle(
                        fontSize: AppTypography.label,
                        color: AppColors.secondaryText(context),
                      ),
                    ),
                    AppGaps.v16,
                    FilledButton.icon(
                      key: const Key('sleep_sync_hc_button'),
                      onPressed: state.isSyncingHealthConnect
                          ? null
                          : () async {
                              if (!state.healthConnectConnected) {
                                final agreed =
                                    await showHealthConnectRationaleDialog(
                                  context,
                                );
                                if (!agreed || !context.mounted) return;
                              }
                              final ok = await controller.syncHealthConnect();
                              if (!context.mounted) return;
                              final nextState =
                                  ref.read(healthDashboardProvider);
                              ScaffoldMessenger.of(context).showSnackBar(
                                SnackBar(
                                  content: Text(
                                    ok
                                        ? 'Đã đồng bộ dữ liệu giấc ngủ từ Health Connect.'
                                        : (nextState.errorMessage ??
                                            nextState.healthConnectStatusLabel),
                                  ),
                                ),
                              );
                            },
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
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
