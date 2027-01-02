// [OWNER: M1] Man hinh Quet Mon an AI Model B + Nhap ten & thanh phan tinh Calo/Macro (T-M1-10 / F19)
import 'dart:async';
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
  static const List<({String dish, String ingredients, String label})> _quickSamples = [
    (
      dish: 'Cơm gà tập gym',
      ingredients: '200g cơm trắng, 150g ức gà áp chảo',
      label: 'Cơm + Ức gà',
    ),
    (
      dish: 'Trà sữa ít đường 500ml',
      ingredients: '',
      label: 'Trà sữa ít đường',
    ),
    (
      dish: '1 chai Sting 330ml',
      ingredients: '',
      label: 'Sting 330ml',
    ),
  ];

  // 0 = Quet anh, 1 = Nhap ten & thanh phan
  int _inputMode = 0;
  File? _selectedImage;
  double _imageAspectRatio = 4.0 / 3.0;
  bool _isAnalyzing = false;
  bool _isSaving = false;
  String _mealType = 'LUNCH';
  String? _errorMessage;
  FoodAnalyzeResultModel? _result;

  final _dishNameCtrl = TextEditingController();
  final _ingredientsCtrl = TextEditingController();
  final List<FoodIngredientDraft> _draftIngredients = [];

  @override
  void initState() {
    super.initState();
    _result = widget.initialResult;
  }

  @override
  void dispose() {
    _dishNameCtrl.dispose();
    _ingredientsCtrl.dispose();
    super.dispose();
  }

  bool get _isTextResult {
    final version = _result?.modelVersion ?? '';
    return version.startsWith('vn-nutrition-');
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

  Future<void> _analyzeTextInput() async {
    final dish = _dishNameCtrl.text.trim();
    final ingText = _ingredientsCtrl.text.trim();
    if (dish.isEmpty && ingText.isEmpty && _draftIngredients.isEmpty) {
      setState(() {
        _errorMessage = 'Vui lòng nhập tên món ăn, thức uống hoặc chọn thành phần.';
      });
      return;
    }

    FocusScope.of(context).unfocus();
    setState(() {
      _errorMessage = null;
      _isAnalyzing = true;
    });

    try {
      final repo = ref.read(foodScanRepositoryProvider);
      final analyzed = await repo.analyzeFoodText(
        dishName: dish,
        ingredientsText: ingText,
        ingredients: List<FoodIngredientDraft>.from(_draftIngredients),
        mealType: _mealType,
      );
      if (!mounted) return;
      setState(() {
        _result = analyzed;
        _isAnalyzing = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isAnalyzing = false;
        _errorMessage = 'Không thể tính toán Calo: $e';
      });
    }
  }

  Future<void> _openIngredientPicker() async {
    final repo = ref.read(foodScanRepositoryProvider);
    final selected = await showModalBottomSheet<FoodIngredientDraft>(
      context: context,
      isScrollControlled: true,
      builder: (sheetCtx) => _IngredientPickerSheet(repo: repo),
    );
    if (selected == null || !mounted) return;
    setState(() {
      _draftIngredients.add(selected);
      _errorMessage = null;
    });
  }

  Future<void> _addItemToResult() async {
    final res = _result;
    if (res == null) return;
    final repo = ref.read(foodScanRepositoryProvider);
    final selected = await showModalBottomSheet<FoodIngredientDraft>(
      context: context,
      isScrollControlled: true,
      builder: (sheetCtx) => _IngredientPickerSheet(repo: repo),
    );
    if (selected == null || selected.suggestion == null || !mounted) return;
    final newItem = DetectedFoodItemModel.fromCatalogSuggestion(
      selected.suggestion!,
      selected.amount,
    );
    setState(() {
      _result = res.copyWithAddedItem(newItem);
    });
  }

  Future<void> _saveToMealLog() async {
    final res = _result;
    if (res == null || res.detectedItems.isEmpty) return;
    setState(() => _isSaving = true);
    try {
      String? persistedImagePath;
      if (!_isTextResult && _selectedImage != null) {
        final savedFile = await ref
            .read(photoPickerServiceProvider)
            .savePrivateMealPhoto(_selectedImage!);
        persistedImagePath = savedFile.path;
      }
      final itemsSummary = res.detectedItems
          .map((e) => '${e.nameVi} (${e.adjustedGrams.round()}${e.unitLabel})')
          .join(' + ');
      final customDish = _inputMode == 1 ? _dishNameCtrl.text.trim() : '';
      final title = customDish.isNotEmpty
          ? (res.detectedItems.length == 1
              ? '$customDish (${res.detectedItems.first.adjustedGrams.round()}${res.detectedItems.first.unitLabel})'
              : '$customDish — $itemsSummary')
          : itemsSummary;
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

  Widget _buildModeToggle() {
    return Row(
      children: [
        Expanded(
          child: _inputMode == 0
              ? FilledButton.icon(
                  onPressed: _isAnalyzing
                      ? null
                      : () => setState(() {
                            _inputMode = 0;
                            _errorMessage = null;
                          }),
                  icon: const Icon(Icons.camera_alt_outlined, size: AppSizes.iconSm),
                  label: const Text(
                    'Quét ảnh',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                )
              : OutlinedButton.icon(
                  onPressed: _isAnalyzing
                      ? null
                      : () => setState(() {
                            _inputMode = 0;
                            _errorMessage = null;
                          }),
                  icon: const Icon(Icons.camera_alt_outlined, size: AppSizes.iconSm),
                  label: const Text(
                    'Quét ảnh',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
        ),
        const SizedBox(width: AppSpacing.sm),
        Expanded(
          child: _inputMode == 1
              ? FilledButton.icon(
                  onPressed: _isAnalyzing
                      ? null
                      : () => setState(() {
                            _inputMode = 1;
                            _errorMessage = null;
                          }),
                  icon: const Icon(Icons.edit_note_outlined, size: AppSizes.iconSm),
                  label: const Text(
                    'Nhập tên món',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                )
              : OutlinedButton.icon(
                  onPressed: _isAnalyzing
                      ? null
                      : () => setState(() {
                            _inputMode = 1;
                            _errorMessage = null;
                          }),
                  icon: const Icon(Icons.edit_note_outlined, size: AppSizes.iconSm),
                  label: const Text(
                    'Nhập tên món',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
        ),
      ],
    );
  }

  Widget _buildCameraSection(FoodAnalyzeResultModel? res) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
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
                  if (res != null && res.detectedItems.isNotEmpty && !_isTextResult)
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
      ],
    );
  }

  Widget _buildTextInputSection() {
    final isEmptyInputs = _dishNameCtrl.text.trim().isEmpty &&
        _ingredientsCtrl.text.trim().isEmpty &&
        _draftIngredients.isEmpty;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Nhập tên & thành phần đồ ăn, thức uống',
              style: TextStyle(
                fontSize: AppTypography.subtitle,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: AppSpacing.sm),
            TextField(
              controller: _dishNameCtrl,
              textInputAction: TextInputAction.next,
              decoration: const InputDecoration(
                labelText: 'Tên món ăn / thức uống',
                hintText: 'VD: Cơm tấm sườn, Trà sữa ít đường 500ml',
                prefixIcon: Icon(Icons.restaurant_outlined),
              ),
              onChanged: (_) => setState(() {}),
            ),
            const SizedBox(height: AppSpacing.sm),
            TextField(
              controller: _ingredientsCtrl,
              minLines: 2,
              maxLines: 4,
              decoration: const InputDecoration(
                labelText: 'Thành phần & định lượng',
                hintText: 'VD: 200g cơm trắng, 150g ức gà, 1 quả trứng, 1 muỗng dầu ăn',
                helperText: 'Để trống nếu chỉ tính theo tên món; nhập thành phần để tính chi tiết.',
                helperMaxLines: 2,
                alignLabelWithHint: true,
              ),
              onChanged: (_) => setState(() {}),
            ),
            if (_draftIngredients.isNotEmpty) ...[
              const SizedBox(height: AppSpacing.sm),
              Wrap(
                spacing: AppSpacing.sm,
                runSpacing: AppSpacing.xs,
                children: List.generate(_draftIngredients.length, (idx) {
                  final ing = _draftIngredients[idx];
                  return InputChip(
                    label: Text(
                      '${ing.nameVi} (${ing.amount.round()}${ing.unitLabel})',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    onDeleted: () {
                      setState(() {
                        _draftIngredients.removeAt(idx);
                      });
                    },
                  );
                }),
              ),
            ],
            if (isEmptyInputs) ...[
              const SizedBox(height: AppSpacing.sm),
              Wrap(
                spacing: AppSpacing.sm,
                runSpacing: AppSpacing.xs,
                children: _quickSamples
                    .map(
                      (s) => ActionChip(
                        label: Text(s.label),
                        onPressed: () {
                          setState(() {
                            _dishNameCtrl.text = s.dish;
                            _ingredientsCtrl.text = s.ingredients;
                            _errorMessage = null;
                          });
                        },
                      ),
                    )
                    .toList(),
              ),
            ],
            const SizedBox(height: AppSpacing.md),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _isAnalyzing ? null : _openIngredientPicker,
                    icon: const Icon(Icons.add_circle_outline, size: AppSizes.iconSm),
                    label: const Text(
                      'Chọn TP',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ),
                const SizedBox(width: AppSpacing.sm),
                Expanded(
                  child: FilledButton.icon(
                    onPressed: _isAnalyzing ? null : _analyzeTextInput,
                    icon: _isAnalyzing
                        ? const SizedBox(
                            width: AppSpacing.md,
                            height: AppSpacing.md,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: Colors.white,
                            ),
                          )
                        : const Icon(Icons.calculate_outlined, size: AppSizes.iconSm),
                    label: Text(
                      _isAnalyzing ? 'Đang tính...' : 'Tính Calo',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final res = _result;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Quét Món ăn AI'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(
          AppSpacing.md,
          AppSpacing.md,
          AppSpacing.md,
          AppSpacing.lg,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
          _buildModeToggle(),
          const SizedBox(height: AppSpacing.sm),

          // Chon bua an
          Wrap(
            spacing: AppSpacing.sm,
            runSpacing: AppSpacing.xs,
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

          if (_inputMode == 0)
            _buildCameraSection(res)
          else
            _buildTextInputSection(),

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
            if (res.unmatchedItems.isNotEmpty) ...[
              const SizedBox(height: AppSpacing.sm),
              Card(
                color: AppColors.tintedSurface(context, AppColors.warningRed),
                child: Padding(
                  padding: const EdgeInsets.all(AppSpacing.md),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(
                        Icons.warning_amber_rounded,
                        size: AppSizes.iconSm,
                        color: AppColors.warningRed,
                      ),
                      const SizedBox(width: AppSpacing.sm),
                      Expanded(
                        child: Text(
                          'Chưa khớp được: ${res.unmatchedItems.join(', ')}. Hãy thử đổi tên hoặc bấm "Chọn TP".',
                          style: const TextStyle(fontSize: AppTypography.label),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],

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
              final itemTitle = _isTextResult
                  ? item.nameVi
                  : '${item.nameVi} (${(item.confidence * 100).round()}%)';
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
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: Text(
                              itemTitle,
                              style: const TextStyle(fontWeight: FontWeight.bold),
                            ),
                          ),
                          const SizedBox(width: AppSpacing.sm),
                          Flexible(
                            child: FittedBox(
                              fit: BoxFit.scaleDown,
                              alignment: Alignment.centerRight,
                              child: Text(
                                item.caloriesRangeText,
                                maxLines: 1,
                                style: const TextStyle(
                                  fontWeight: FontWeight.bold,
                                  color: AppColors.calorieOrange,
                                ),
                              ),
                            ),
                          ),
                          if (res.detectedItems.length > 1)
                            IconButton(
                              tooltip: 'Xóa mục này',
                              visualDensity: VisualDensity.compact,
                              padding: EdgeInsets.zero,
                              constraints: const BoxConstraints(
                                minWidth: 28,
                                minHeight: 28,
                              ),
                              icon: const Icon(Icons.close, size: AppSizes.iconSm),
                              onPressed: () {
                                setState(() {
                                  _result = res.copyWithRemovedItem(idx);
                                });
                              },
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

            // Bat buoc hien thi Disclaimer duoi ket qua AI (AGENTS.md & F26)
            OutlinedButton.icon(
              onPressed: _isAnalyzing || _isSaving ? null : _addItemToResult,
              icon: const Icon(Icons.add_circle_outline, size: AppSizes.iconSm),
              label: const Text('Thêm món / thành phần'),
            ),
            const SizedBox(height: AppSpacing.sm),

            Card(
              color: AppColors.subtleSurface(context),
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(
                      Icons.info_outline,
                      size: AppSizes.iconSm,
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
              onPressed:
                  (_isSaving || res.detectedItems.isEmpty) ? null : _saveToMealLog,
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
      ),
    );
  }
}

class _IngredientPickerSheet extends StatefulWidget {
  final FoodScanRepository repo;

  const _IngredientPickerSheet({required this.repo});

  @override
  State<_IngredientPickerSheet> createState() => _IngredientPickerSheetState();
}

class _IngredientPickerSheetState extends State<_IngredientPickerSheet> {
  final _searchCtrl = TextEditingController();
  final _amountCtrl = TextEditingController();
  Timer? _debounce;
  bool _loading = true;
  List<FoodCatalogSuggestion> _items = const [];
  FoodCatalogSuggestion? _selected;

  @override
  void initState() {
    super.initState();
    _runSearch('');
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchCtrl.dispose();
    _amountCtrl.dispose();
    super.dispose();
  }

  Future<void> _runSearch(String query) async {
    setState(() => _loading = true);
    try {
      final results = await widget.repo.searchFoodCatalog(query);
      if (!mounted) return;
      setState(() {
        _items = results;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loading = false);
    }
  }

  void _onQueryChanged(String q) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 220), () => _runSearch(q));
  }

  @override
  Widget build(BuildContext context) {
    final bottomInset = MediaQuery.of(context).viewInsets.bottom;
    final sel = _selected;

    return Padding(
      padding: EdgeInsets.fromLTRB(
        AppSpacing.md,
        AppSpacing.md,
        AppSpacing.md,
        bottomInset + AppSpacing.md,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Chọn món / thành phần',
            style: TextStyle(
              fontSize: AppTypography.title,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: AppSpacing.sm),
          TextField(
            controller: _searchCtrl,
            decoration: const InputDecoration(
              prefixIcon: Icon(Icons.search),
              labelText: 'Tìm không dấu (VD: uc ga, sting, sua, dau an...)',
            ),
            onChanged: _onQueryChanged,
          ),
          const SizedBox(height: AppSpacing.sm),
          SizedBox(
            height: 240,
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _items.isEmpty
                    ? Center(
                        child: Text(
                          'Không tìm thấy thành phần phù hợp.',
                          style: TextStyle(
                            color: AppColors.secondaryText(context),
                          ),
                        ),
                      )
                    : ListView.builder(
                        itemCount: _items.length,
                        itemBuilder: (_, idx) {
                          final item = _items[idx];
                          final isSelected = sel?.classCode == item.classCode;
                          return ListTile(
                            dense: true,
                            selected: isSelected,
                            leading: Icon(
                              item.unitLabel == 'ml'
                                  ? Icons.local_drink_outlined
                                  : Icons.restaurant_outlined,
                              size: AppSizes.iconSm,
                            ),
                            title: Text(
                              item.nameVi,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                            subtitle: Text(
                              '${item.kcalPer100g.round()} kcal / 100${item.unitLabel} · '
                              'P ${item.proteinPer100g}g',
                            ),
                            trailing: isSelected
                                ? const Icon(
                                    Icons.check_circle,
                                    color: AppColors.primary,
                                  )
                                : null,
                            onTap: () {
                              setState(() {
                                _selected = item;
                                _amountCtrl.text =
                                    item.defaultServingG.round().toString();
                              });
                            },
                          );
                        },
                      ),
          ),
          if (sel != null) ...[
            const Divider(),
            Row(
              children: [
                Expanded(
                  flex: 2,
                  child: TextField(
                    controller: _amountCtrl,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    decoration: InputDecoration(
                      labelText: 'Số lượng (${sel.unitLabel})',
                    ),
                  ),
                ),
                const SizedBox(width: AppSpacing.sm),
                Expanded(
                  flex: 1,
                  child: FilledButton(
                    onPressed: () {
                      final parsed = double.tryParse(
                            _amountCtrl.text.trim().replaceAll(',', '.'),
                          ) ??
                          sel.defaultServingG;
                      final clamped = parsed.clamp(1.0, 5000.0);
                      Navigator.of(context).pop(
                        FoodIngredientDraft(
                          classCode: sel.classCode,
                          nameVi: sel.nameVi,
                          amount: clamped,
                          unitLabel: sel.unitLabel,
                          suggestion: sel,
                        ),
                      );
                    },
                    child: const Text('Thêm'),
                  ),
                ),
              ],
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
