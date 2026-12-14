// [OWNER: M2] Widget 3D Hybrid glTF-Native (Three.js Offline) dung chung cho Phong tap 3D (F07-F13) va Ban do Phuc hoi 3D (F23)
import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../../../../core/theme/app_theme.dart';
import '../../data/local_3d_asset_server.dart';

/// 11 dinh danh Material co bap bat buoc khop 1-1 voi Blender MCP & AI Model C
class MuscleMaterialIds {
  MuscleMaterialIds._();

  static const String chest = 'Mat_Muscle_Chest';
  static const String shoulders = 'Mat_Muscle_Shoulders';
  static const String biceps = 'Mat_Muscle_Biceps';
  static const String triceps = 'Mat_Muscle_Triceps';
  static const String backLats = 'Mat_Muscle_Back_Lats';
  static const String traps = 'Mat_Muscle_Traps';
  static const String absCore = 'Mat_Muscle_Abs_Core';
  static const String glutes = 'Mat_Muscle_Glutes';
  static const String quads = 'Mat_Muscle_Quads';
  static const String hamstrings = 'Mat_Muscle_Hamstrings';
  static const String calves = 'Mat_Muscle_Calves';

  static const List<String> all = [
    chest,
    shoulders,
    biceps,
    triceps,
    backLats,
    traps,
    absCore,
    glutes,
    quads,
    hamstrings,
    calves,
  ];

  static const Map<String, String> _labelsVi = {
    chest: 'Cơ Ngực (Pectorals)',
    shoulders: 'Cơ Vai (Deltoids)',
    biceps: 'Cơ Tay trước (Biceps)',
    triceps: 'Cơ Tay sau (Triceps)',
    backLats: 'Cơ Lưng Xô (Lats)',
    traps: 'Cơ Cầu vai & Lưng trên (Traps)',
    absCore: 'Cơ Bụng & Lõi (Core)',
    glutes: 'Cơ Mông (Glutes)',
    quads: 'Cơ Đùi trước (Quads)',
    hamstrings: 'Cơ Đùi sau (Hamstrings)',
    calves: 'Cơ Bắp chân (Calves)',
  };

  static String labelVi(String materialId) =>
      _labelsVi[materialId] ?? materialId;
}

enum CameraPreset3D { front, side, back, top }

/// Trong so bien doi hinh the 3D (Morph Targets) dieu khien truc tiep o 60 FPS.
class BodyMorphWeights {
  final double slim;
  final double bodyFat;
  final double muscleMass;

  const BodyMorphWeights({
    this.slim = 0.0,
    this.bodyFat = 0.0,
    this.muscleMass = 0.0,
  });

  static const zero = BodyMorphWeights();

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is BodyMorphWeights &&
        (slim * 1000).round() == (other.slim * 1000).round() &&
        (bodyFat * 1000).round() == (other.bodyFat * 1000).round() &&
        (muscleMass * 1000).round() == (other.muscleMass * 1000).round();
  }

  @override
  int get hashCode => Object.hash(
        (slim * 1000).round(),
        (bodyFat * 1000).round(),
        (muscleMass * 1000).round(),
      );
}

enum BodyAvatarPreset {
  maleSlim(
    code: 'MALE_SLIM',
    labelVi: 'Nam - Thon gầy',
    shortLabelVi: 'Nam Gầy',
    isFemale: false,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin.glb',
    defaultMorph: BodyMorphWeights(slim: 0.85),
    scaleX: 0.94,
    scaleY: 1.0,
    scaleZ: 0.94,
  ),
  maleFit(
    code: 'MALE_FIT',
    labelVi: 'Nam - Thể thao chuẩn',
    shortLabelVi: 'Nam Chuẩn',
    isFemale: false,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin.glb',
    defaultMorph: BodyMorphWeights.zero,
    scaleX: 1.0,
    scaleY: 1.0,
    scaleZ: 1.0,
  ),
  maleBulk(
    code: 'MALE_BULK',
    labelVi: 'Nam - Cơ bắp V-Taper',
    shortLabelVi: 'Nam Cơ bắp',
    isFemale: false,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin.glb',
    defaultMorph: BodyMorphWeights(bodyFat: 0.05, muscleMass: 0.92),
    scaleX: 1.06,
    scaleY: 1.01,
    scaleZ: 1.05,
  ),
  maleHeavy(
    code: 'MALE_HEAVY',
    labelVi: 'Nam - Đầy đặn',
    shortLabelVi: 'Nam Đầy đặn',
    isFemale: false,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin.glb',
    defaultMorph: BodyMorphWeights(bodyFat: 0.88, muscleMass: 0.22),
    scaleX: 1.09,
    scaleY: 1.0,
    scaleZ: 1.10,
  ),
  femaleSlim(
    code: 'FEMALE_SLIM',
    labelVi: 'Nữ - Thon mảnh',
    shortLabelVi: 'Nữ Mảnh',
    isFemale: true,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin_female.glb',
    defaultMorph: BodyMorphWeights(slim: 0.82),
    scaleX: 0.88,
    scaleY: 0.94,
    scaleZ: 0.88,
  ),
  femaleFit(
    code: 'FEMALE_FIT',
    labelVi: 'Nữ - Fitness chuẩn',
    shortLabelVi: 'Nữ Fitness',
    isFemale: true,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin_female.glb',
    defaultMorph: BodyMorphWeights.zero,
    scaleX: 0.92,
    scaleY: 0.94,
    scaleZ: 0.92,
  ),
  femaleToned(
    code: 'FEMALE_TONED',
    labelVi: 'Nữ - Mông & Đùi săn',
    shortLabelVi: 'Nữ Săn chắc',
    isFemale: true,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin_female.glb',
    defaultMorph: BodyMorphWeights(slim: 0.15, muscleMass: 0.90),
    scaleX: 0.93,
    scaleY: 0.94,
    scaleZ: 0.95,
  ),
  femaleCurvy(
    code: 'FEMALE_CURVY',
    labelVi: 'Nữ - Đầy đặn',
    shortLabelVi: 'Nữ Đầy đặn',
    isFemale: true,
    mannequinAssetPath: 'assets/3d_bundled/base_mannequin_female.glb',
    defaultMorph: BodyMorphWeights(bodyFat: 0.85, muscleMass: 0.15),
    scaleX: 0.98,
    scaleY: 0.94,
    scaleZ: 1.00,
  );

  final String code;
  final String labelVi;
  final String shortLabelVi;
  final bool isFemale;
  final String mannequinAssetPath;
  final BodyMorphWeights defaultMorph;
  final double scaleX;
  final double scaleY;
  final double scaleZ;

  const BodyAvatarPreset({
    required this.code,
    required this.labelVi,
    required this.shortLabelVi,
    required this.isFemale,
    required this.mannequinAssetPath,
    required this.defaultMorph,
    required this.scaleX,
    required this.scaleY,
    required this.scaleZ,
  });

  String get baseMannequinAssetPath => mannequinAssetPath;

  String get masterMannequinAssetPath => isFemale
      ? 'assets/3d_bundled/base_mannequin_female.glb'
      : 'assets/3d_bundled/base_mannequin.glb';

  static BodyAvatarPreset fromCode(String? raw) {
    final upper = raw?.toUpperCase();
    for (final p in values) {
      if (p.code == upper) return p;
    }
    return BodyAvatarPreset.maleFit;
  }

  static List<BodyAvatarPreset> forGender(String gender) {
    final wantFemale = gender.toUpperCase() == 'FEMALE';
    return values.where((p) => p.isFemale == wantFemale).toList();
  }
}

/// Giao dien cong khai da duoc khoa de dung chung cho F07-F13 (M2) va F23 (M2/M4 contract).
class Muscle3DViewerWidget extends StatefulWidget {
  final String glbAssetOrUrl;
  final Map<String, Color> muscleColorsMap;
  final String animationName;
  final double playbackSpeed;
  final CameraPreset3D cameraPreset;
  final ValueChanged<String>? onMuscleTap;
  final VoidCallback? onModelLoaded;
  final bool isPlaying;
  final double height;
  final double? normalizedProgress;
  final BodyAvatarPreset avatarPreset;
  final BodyMorphWeights? bodyMorph;

  const Muscle3DViewerWidget({
    super.key,
    required this.glbAssetOrUrl,
    this.muscleColorsMap = const {},
    this.animationName = 'Anim_GoodForm',
    this.playbackSpeed = 1.0,
    this.cameraPreset = CameraPreset3D.front,
    this.onMuscleTap,
    this.onModelLoaded,
    this.isPlaying = true,
    this.height = 340,
    this.normalizedProgress,
    this.avatarPreset = BodyAvatarPreset.maleFit,
    this.bodyMorph,
  });

  /// Tranh nhan doi ty le thu nho / phong to khi dang tai san cac mannequin 3D chuyen biet.
  static ({double x, double y, double z}) effectiveScaleFor(
    BodyAvatarPreset preset,
    String glbAssetOrUrl,
  ) {
    if (glbAssetOrUrl.contains('base_mannequin')) {
      return (x: 1.0, y: 1.0, z: 1.0);
    }
    return (x: preset.scaleX, y: preset.scaleY, z: preset.scaleZ);
  }

  @override
  State<Muscle3DViewerWidget> createState() => _Muscle3DViewerWidgetState();
}

class _Muscle3DViewerWidgetState extends State<Muscle3DViewerWidget> {
  static const String _maleMannequinAsset = 'assets/3d_bundled/base_mannequin.glb';
  static const String _femaleMannequinAsset =
      'assets/3d_bundled/base_mannequin_female.glb';

  late final WebViewController _webController;
  bool _isPageReady = false;
  bool _isModelLoaded = false;
  bool _disposed = false;
  String? _errorMessage;
  Timer? _loadTimeoutTimer;

  @override
  void initState() {
    super.initState();
    _webController = WebViewController()
      ..setBackgroundColor(AppColors.stageCanvas)
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setNavigationDelegate(
        NavigationDelegate(
          onNavigationRequest: (request) {
            final uri = Uri.tryParse(request.url);
            if (uri != null &&
                (uri.host == '127.0.0.1' || uri.host == 'localhost')) {
              return NavigationDecision.navigate;
            }
            return NavigationDecision.prevent;
          },
        ),
      )
      ..addJavaScriptChannel(
        'VigorMuscleChannel',
        onMessageReceived: (message) {
          widget.onMuscleTap?.call(message.message);
        },
      )
      ..addJavaScriptChannel(
        'VigorStatusChannel',
        onMessageReceived: (message) {
          if (!mounted || _disposed) return;
          if (message.message == 'ready') {
            _isPageReady = true;
            _pushStateToViewer();
          } else if (message.message == 'loaded') {
            _loadTimeoutTimer?.cancel();
            setState(() {
              _isModelLoaded = true;
              _errorMessage = null;
            });
            widget.onModelLoaded?.call();
          } else if (message.message.startsWith('error')) {
            _loadTimeoutTimer?.cancel();
            setState(() {
              _errorMessage = 'Không thể tải mô hình 3D.';
            });
          }
        },
      );

    _startLoadWatchdog();
    _initServerAndLoad();
  }

  Future<void> _initServerAndLoad() async {
    try {
      await Local3DAssetServer.instance.ensureStarted();
      if (!mounted || _disposed) return;
      await _webController.loadRequest(
        Uri.parse(Local3DAssetServer.instance.resolveViewerPageUrl()),
      );
    } catch (_) {
      if (!mounted || _disposed) return;
      _loadTimeoutTimer?.cancel();
      setState(() {
        _errorMessage = 'Không thể khởi tạo máy chủ đồ họa 3D cục bộ.';
      });
    }
  }

  void _startLoadWatchdog() {
    _loadTimeoutTimer?.cancel();
    _loadTimeoutTimer = Timer(const Duration(seconds: 15), () {
      if (!mounted || _disposed || _isModelLoaded) return;
      setState(() {
        _errorMessage = 'Không thể dựng mô hình 3D. Vui lòng thử tải lại.';
      });
    });
  }

  void _retryLoad() {
    setState(() {
      _isModelLoaded = false;
      _errorMessage = null;
    });
    _startLoadWatchdog();
    if (_isPageReady && Local3DAssetServer.instance.baseUri != null) {
      _pushStateToViewer();
    } else {
      _initServerAndLoad();
    }
  }

  static double _srgbToLinear(double c) {
    if (c <= 0.04045) return c / 12.92;
    return math.pow((c + 0.055) / 1.055, 2.4).toDouble();
  }

  static String _cameraPresetName(CameraPreset3D preset) {
    switch (preset) {
      case CameraPreset3D.front:
        return 'front';
      case CameraPreset3D.side:
        return 'side';
      case CameraPreset3D.back:
        return 'back';
      case CameraPreset3D.top:
        return 'top';
    }
  }

  BodyMorphWeights get _effectiveMorph =>
      widget.bodyMorph ?? widget.avatarPreset.defaultMorph;

  Map<String, List<double>> _buildFullLinearColorPayload(
    Map<String, Color> overrides,
  ) {
    const neutral = [0.341, 0.341, 0.341, 1.0];
    final payload = <String, List<double>>{};
    for (final matId in MuscleMaterialIds.all) {
      final color = overrides[matId];
      if (color == null) {
        payload[matId] = neutral;
      } else {
        payload[matId] = [
          _srgbToLinear(color.r),
          _srgbToLinear(color.g),
          _srgbToLinear(color.b),
          color.a,
        ];
      }
    }
    return payload;
  }

  Map<String, dynamic> _buildFullStatePayload() {
    final server = Local3DAssetServer.instance;
    final target = widget.glbAssetOrUrl.trim();
    final isMannequinMode = target.contains('base_mannequin');
    final isFemale = target.contains('base_mannequin_female') ||
        (!isMannequinMode && widget.avatarPreset.isFemale);
    final morph = _effectiveMorph;

    return {
      'mode': isMannequinMode ? 'mannequin' : 'hybrid',
      'targetUrl': isMannequinMode ? '' : server.resolveGlbHttpUrl(target),
      'maleMannequinUrl': server.resolveGlbHttpUrl(_maleMannequinAsset),
      'femaleMannequinUrl': server.resolveGlbHttpUrl(_femaleMannequinAsset),
      'isFemale': isFemale,
      'morph': [morph.slim, morph.bodyFat, morph.muscleMass],
      'colors': _buildFullLinearColorPayload(widget.muscleColorsMap),
      'cameraPreset': _cameraPresetName(widget.cameraPreset),
      'animationName': widget.animationName,
      'playbackSpeed': widget.playbackSpeed,
      'isPlaying': isMannequinMode ? false : widget.isPlaying,
      'normalizedProgress': widget.normalizedProgress,
    };
  }

  void _pushStateToViewer() {
    if (!_isPageReady || Local3DAssetServer.instance.baseUri == null) return;
    final payload = jsonEncode(_buildFullStatePayload());
    _runJs('window.vigorSetState && window.vigorSetState($payload);');
  }

  Future<void> _runJs(String script) async {
    if (_disposed) return;
    try {
      await _webController.runJavaScript(script);
    } catch (_) {
      // Ignore transient calls before WebView finishes mounting
    }
  }

  @override
  void didUpdateWidget(covariant Muscle3DViewerWidget oldWidget) {
    super.didUpdateWidget(oldWidget);

    if (oldWidget.glbAssetOrUrl != widget.glbAssetOrUrl) {
      setState(() {
        _isModelLoaded = false;
        _errorMessage = null;
      });
      _startLoadWatchdog();
      _pushStateToViewer();
      return;
    }

    if (!_isPageReady) return;

    if (!mapEquals(oldWidget.muscleColorsMap, widget.muscleColorsMap)) {
      final payload = jsonEncode(
        _buildFullLinearColorPayload(widget.muscleColorsMap),
      );
      _runJs('window.vigorApplyColors && window.vigorApplyColors($payload);');
    }

    if (oldWidget.cameraPreset != widget.cameraPreset) {
      final presetName = jsonEncode(_cameraPresetName(widget.cameraPreset));
      _runJs('window.vigorSetCamera && window.vigorSetCamera($presetName);');
    }

    if (oldWidget.animationName != widget.animationName ||
        oldWidget.playbackSpeed != widget.playbackSpeed ||
        oldWidget.isPlaying != widget.isPlaying) {
      final anim = jsonEncode(widget.animationName);
      _runJs(
        'window.vigorSetAnim && window.vigorSetAnim($anim, ${widget.playbackSpeed}, ${widget.isPlaying});',
      );
    }

    if (widget.normalizedProgress != null &&
        oldWidget.normalizedProgress != widget.normalizedProgress) {
      _runJs(
        'window.vigorSeekNormalized && window.vigorSeekNormalized(${widget.normalizedProgress});',
      );
    }

    final oldMorph = oldWidget.bodyMorph ?? oldWidget.avatarPreset.defaultMorph;
    final nextMorph = _effectiveMorph;
    if (oldWidget.avatarPreset != widget.avatarPreset) {
      _runJs(
        'window.vigorSetAvatar && window.vigorSetAvatar(${widget.avatarPreset.isFemale}, ${nextMorph.slim}, ${nextMorph.bodyFat}, ${nextMorph.muscleMass});',
      );
    } else if (oldMorph != nextMorph) {
      _runJs(
        'window.vigorSetBodyMorph && window.vigorSetBodyMorph(${nextMorph.slim}, ${nextMorph.bodyFat}, ${nextMorph.muscleMass});',
      );
    }
  }

  @override
  void dispose() {
    _disposed = true;
    _loadTimeoutTimer?.cancel();
    _loadTimeoutTimer = null;
    try {
      _webController.runJavaScript(
        'try{window.vigorDispose&&window.vigorDispose();}catch(_){}',
      );
    } catch (_) {}
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      height: widget.height,
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: AppColors.stageCanvas,
        borderRadius: BorderRadius.circular(AppRadius.md),
      ),
      child: Stack(
        children: [
          WebViewWidget(controller: _webController),
          if (!_isModelLoaded)
            Positioned.fill(
              child: ColoredBox(
                color: AppColors.stageCanvas,
                child: Center(
                  child: _errorMessage != null
                      ? Padding(
                          padding: const EdgeInsets.symmetric(horizontal: AppSpacing.md),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(
                                Icons.warning_amber_rounded,
                                color: Colors.amber,
                                size: 32,
                              ),
                              const SizedBox(height: AppSpacing.sm),
                              Text(
                                _errorMessage!,
                                textAlign: TextAlign.center,
                                style: const TextStyle(
                                  color: Colors.white70,
                                  fontSize: AppTypography.body,
                                ),
                              ),
                              const SizedBox(height: AppSpacing.md),
                              OutlinedButton.icon(
                                onPressed: _retryLoad,
                                icon: const Icon(
                                  Icons.refresh,
                                  size: 18,
                                  color: Colors.white,
                                ),
                                label: const Text(
                                  'Thử tải lại',
                                  style: TextStyle(color: Colors.white),
                                ),
                                style: OutlinedButton.styleFrom(
                                  side: const BorderSide(color: Colors.white38),
                                ),
                              ),
                            ],
                          ),
                        )
                      : const Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            CircularProgressIndicator(strokeWidth: 2.5),
                            SizedBox(height: AppSpacing.sm),
                            Text(
                              'Đang dựng mô hình 3D...',
                              style: TextStyle(
                                color: Colors.white70,
                                fontSize: AppTypography.label,
                              ),
                            ),
                          ],
                        ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
