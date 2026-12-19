// [OWNER: M1] Man hinh Quet Mon an AI Model B + Ve BBox + Thanh keo Gram + Disclaimer (T-M1-10 / F19)
import 'dart:io';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/platform/photo_picker_service.dart';
import '../../../../core/theme/app_theme.dart';
import '../../data/health_repository.dart';
import '../data/food_scan_repository.dart';

class FoodScanScreen extends ConsumerStatefulWidget {
  final FoodAnalyzeResultModel? initialResult;

  const FoodScanScreen({super.key, this.initialResult});

  @override
  ConsumerState<FoodScanScreen> createState() => _FoodScanScreenState();
}

class _FoodScanScreenState extends ConsumerState<FoodScanScreen> {
  File? _selectedImage;
  double _imageAspectRatio = 4.0 / 3.0;
  bool _isAnalyzing = false;
  bool _isSaving = false;
  String _mealType = 'LUNCH';
  String? _errorMessage;
  FoodAnalyzeResultModel? _result;

  @override
  void initState() {
    super.initState();
    _result = widget.initialResult;
  }

  Future<void> _pickAndAnalyze({required bool fromCamera}) async {
    setState(() {
      _errorMessage = null;
    });
    final picker = ref.read(photoPickerServiceProvider);
    final File? file = fromCamera
        ? await picker.captureFromCameraCompressed()
        : await picker.pickFromGalleryCompressed();
    if (file == null) return;

    var ratio = 4.0 / 3.0;
    try {
      final bytes = await file.readAsBytes();
      final decoded = await decodeImageFromList(bytes);
      if (decoded.width > 0 && decoded.height > 0) {
        ratio = decoded.width / decoded.height;
      }
      decoded.dispose();
    } catch (_) {}
    if (!mounted) return;

    setState(() {
      _selectedImage = file;
      _imageAspectRatio = ratio;
      _isAnalyzing = true;
      _result = null;
    });

    try {
      final repo = ref.read(foodScanRepositoryProvider);
      final analyzed = await repo.analyzeFoodImage(file, mealType: _mealType);
      if (!mounted) return;
      setState(() {
        _result = analyzed;
        _isAnalyzing = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isAnalyzing = false;
        _errorMessage = 'Không thể phân tích món ăn: $e';
      });
    }
  }

  Future<void> _saveToMealLog() async {
    final res = _result;
    if (res == null || res.detectedItems.isEmpty) return;
    setState(() => _isSaving = true);
    try {
      String? persistedImagePath;
      if (_selectedImage != null) {
        final savedFile = await ref
            .read(photoPickerServiceProvider)
            .savePrivateMealPhoto(_selectedImage!);
        persistedImagePath = savedFile.path;
      }
      final title = res.detectedItems
          .map((e) => '${e.nameVi} (${e.adjustedGrams.round()}${e.unitLabel})')
          .join(' + ');
      await ref.read(healthDashboardProvider.notifier).addMeal(
            mealType: _mealType,
            title: title,
            calories: res.totalCalories,
            proteinG: res.totalProteinG,
            carbsG: res.totalCarbsG,
            fatG: res.totalFatG,
            localImagePath: persistedImagePath,
            aiDetectedItems: res.detectedItems.map((e) => e.toJson()).toList(),
          );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Đã lưu ${res.totalCalories.round()} kcal vào Nhật ký Calo!',
          ),
        ),
      );
      context.pop();
    } finally {
      if (mounted) setState(() => _isSaving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final res = _result;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Quét Món ăn AI'),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(AppSpacing.md, AppSpacing.md, AppSpacing.md, AppSpacing.lg),
        children: [
          // Chon anh bang Android Photo Picker API (khong xin READ_MEDIA_IMAGES)
          Row(
            children: [
              Expanded(
                child: FilledButton.icon(
                  onPressed: _isAnalyzing
                      ? null
                      : () => _pickAndAnalyze(fromCamera: true),
                  icon: const Icon(Icons.camera_alt_outlined),
                  label: const Text('Chụp món ăn'),
                ),
              ),
              const SizedBox(width: AppSpacing.sm),
              Expanded(
                child: FilledButton.tonalIcon(
                  onPressed: _isAnalyzing
                      ? null
                      : () => _pickAndAnalyze(fromCamera: false),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: const Text('Chọn từ thư viện'),
                ),
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),

          // Chon bua an
          Wrap(
            spacing: 6,
            children: const [
              ('BREAKFAST', 'Sáng'),
              ('LUNCH', 'Trưa'),
              ('DINNER', 'Tối'),
              ('SNACK', 'Phụ'),
            ]
                .map(
                  (slot) => ChoiceChip(
                    label: Text(slot.$2),
                    selected: _mealType == slot.$1,
                    onSelected: (_) => setState(() => _mealType = slot.$1),
                  ),
                )
                .toList(),
          ),
          const SizedBox(height: AppSpacing.md),

          // Hinh anh + Bounding Box Overlay
          if (_selectedImage != null)
            ClipRRect(
              borderRadius: BorderRadius.circular(AppRadius.md),
              child: AspectRatio(
                aspectRatio: _imageAspectRatio,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    Image.file(_selectedImage!, fit: BoxFit.fill),
                    if (res != null && res.detectedItems.isNotEmpty)
                      CustomPaint(
                        painter: _FoodBboxPainter(res.detectedItems),
                      ),
                    if (_isAnalyzing)
                      Container(
                        color: Colors.black54,
                        child: const Center(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              CircularProgressIndicator(color: Colors.white),
                              SizedBox(height: AppSpacing.sm),
                              Text(
                                'AI đang nhận diện món ăn...',
                                style: TextStyle(color: Colors.white),
                              ),
                            ],
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            )
          else
            Container(
              constraints: const BoxConstraints(minHeight: 160),
              decoration: BoxDecoration(
                color: AppColors.subtleSurface(context),
                borderRadius: BorderRadius.circular(AppRadius.md),
                border: Border.all(color: AppColors.subtleBorder(context)),
              ),
              child: Center(
                child: Padding(
                  padding: const EdgeInsets.all(AppSpacing.md),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        Icons.fastfood_outlined,
                        size: 42,
                        color: AppColors.secondaryText(context),
                      ),
                      const SizedBox(height: AppSpacing.sm),
                      Text(
                        'Chụp hoặc chọn ảnh bữa ăn để AI nhận diện và ước tính dinh dưỡng.',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          color: AppColors.secondaryText(context),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),

          if (_errorMessage != null) ...[
            const SizedBox(height: AppSpacing.sm),
            Card(
              color: AppColors.tintedSurface(context, AppColors.warningRed),
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Text(_errorMessage!),
              ),
            ),
          ],

          if (res != null) ...[
            const SizedBox(height: AppSpacing.md),
            Card(
              color: AppColors.tintedSurface(context, AppColors.calorieOrange),
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Ước tính: ${res.totalCaloriesRangeText}',
                      style: const TextStyle(
                        fontSize: AppTypography.title,
                        fontWeight: FontWeight.bold,
                        color: AppColors.calorieOrange,
                      ),
                    ),
                    const SizedBox(height: AppSpacing.xs),
                    Text(
                      'Đạm: ${res.totalProteinG.toStringAsFixed(1)}g · '
                      'Tinh bột: ${res.totalCarbsG.toStringAsFixed(1)}g · '
                      'Chất béo: ${res.totalFatG.toStringAsFixed(1)}g',
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.sm),

            ...List.generate(res.detectedItems.length, (idx) {
              final item = res.detectedItems[idx];
              final sliderMin = item.isBeverage
                  ? 10.0
                  : (item.baseEstimatedGrams < 20.0 || item.adjustedGrams < 20.0
                      ? 1.0
                      : 10.0);
              final baseMax = item.isBeverage
                  ? 1000.0
                  : (item.baseEstimatedGrams < 25.0 ? 200.0 : 600.0);
              final sliderMax = math.max(
                baseMax,
                ((item.adjustedGrams / 50.0).ceil() * 50.0)
                    .toDouble()
                    .clamp(baseMax, 1500.0),
              );
              final span = sliderMax - sliderMin;
              final int divisions;
              if (sliderMin == 1.0 && sliderMax <= 200.0) {
                divisions = span.round().clamp(1, 200);
              } else {
                final step = span <= 600.0 ? 5.0 : 10.0;
                divisions = (span / step).round().clamp(1, 200);
              }
              return Card(
                margin: const EdgeInsets.only(bottom: AppSpacing.sm),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(
                    AppSpacing.md,
                    AppSpacing.md,
                    AppSpacing.md,
                    AppSpacing.xs,
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Text(
                              '${item.nameVi} (${(item.confidence * 100).round()}%)',
                              style: const TextStyle(fontWeight: FontWeight.bold),
                            ),
                          ),
                          const SizedBox(width: AppSpacing.sm),
                          Text(
                            item.caloriesRangeText,
                            style: const TextStyle(
                              fontWeight: FontWeight.bold,
                              color: AppColors.calorieOrange,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: AppSpacing.xs),
                      Text(
                        'Ước lượng: ~${item.adjustedGrams.round()} ${item.unitLabel} · '
                        'P ${item.proteinG}g · C ${item.carbsG}g · F ${item.fatG}g',
                        style: const TextStyle(fontSize: AppTypography.body),
                      ),
                      Slider(
                        value: item.adjustedGrams.clamp(sliderMin, sliderMax),
                        min: sliderMin,
                        max: sliderMax,
                        divisions: divisions,
                        label: '${item.adjustedGrams.round()} ${item.unitLabel}',
                        onChanged: (grams) {
                          setState(() {
                            _result = res.copyWithItemGrams(idx, grams);
                          });
                        },
                      ),
                    ],
                  ),
                ),
              );
            }),

            // Bat buoc hien thi Disclaimer duoi ket qua AI Model B (AGENTS.md & F26)
            Card(
              color: AppColors.subtleSurface(context),
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(
                      Icons.info_outline,
                      size: 18,
                      color: AppColors.secondaryText(context),
                    ),
                    const SizedBox(width: AppSpacing.sm),
                    Expanded(
                      child: Text(
                        res.disclaimer,
                        style: TextStyle(
                          fontSize: AppTypography.label,
                          color: AppColors.secondaryText(context),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.md),

            FilledButton.icon(
              onPressed: _isSaving ? null : _saveToMealLog,
              icon: const Icon(Icons.save_alt),
              label: Text(
                _isSaving
                    ? 'Đang lưu...'
                    : 'Lưu vào Nhật ký (${res.totalCaloriesRangeText})',
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _FoodBboxPainter extends CustomPainter {
  final List<DetectedFoodItemModel> items;

  _FoodBboxPainter(this.items);

  @override
  void paint(Canvas canvas, Size size) {
    const palette = AppColors.bboxPalette;

    for (var i = 0; i < items.length; i++) {
      final item = items[i];
      if (item.bboxNorm.length < 4) continue;
      final color = palette[i % palette.length];
      final rect = Rect.fromLTRB(
        item.bboxNorm[0].clamp(0.0, 1.0) * size.width,
        item.bboxNorm[1].clamp(0.0, 1.0) * size.height,
        item.bboxNorm[2].clamp(0.0, 1.0) * size.width,
        item.bboxNorm[3].clamp(0.0, 1.0) * size.height,
      );

      final borderPaint = Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.5;
      canvas.drawRect(rect, borderPaint);

      final textPainter = TextPainter(
        text: TextSpan(
          text: ' ${item.nameVi} ${(item.confidence * 100).round()}% ',
          style: const TextStyle(
            color: Colors.white,
            fontSize: AppTypography.micro,
            fontWeight: FontWeight.bold,
          ),
        ),
        maxLines: 1,
        ellipsis: '…',
        textDirection: TextDirection.ltr,
      )..layout(maxWidth: (size.width * 0.52).clamp(110.0, size.width - 8));

      final boxW = (textPainter.width + 4).clamp(0.0, size.width);
      final boxLeft =
          rect.left.clamp(0.0, (size.width - boxW).clamp(0.0, size.width));
      final labelBg = Rect.fromLTWH(
        boxLeft,
        (rect.top - 18).clamp(0.0, size.height - 18),
        boxW,
        18,
      );
      canvas.drawRect(labelBg, Paint()..color = color);
      textPainter.paint(canvas, Offset(labelBg.left + 2, labelBg.top + 2));
    }
  }

  @override
  bool shouldRepaint(covariant _FoodBboxPainter oldDelegate) =>
      oldDelegate.items != items;
}
