// [OWNER: M2] Automated 20-cycle Muscle3DViewerWidget Lifecycle & Bridge Stress Test (T-M2-14 baseline)
// ignore_for_file: depend_on_referenced_packages
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/features/gym3d/data/local_3d_asset_server.dart';
import 'package:vigorai_app/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart';
import 'package:webview_flutter_platform_interface/webview_flutter_platform_interface.dart';

class _FakeNavigationDelegate extends PlatformNavigationDelegate {
  _FakeNavigationDelegate(super.params) : super.implementation();

  @override
  Future<void> setOnNavigationRequest(
    NavigationRequestCallback onNavigationRequest,
  ) async {}
}

class _FakeWebViewController extends PlatformWebViewController {
  final List<String> jsLog;

  _FakeWebViewController(super.params, this.jsLog) : super.implementation();

  @override
  Future<void> setBackgroundColor(Color color) async {}

  @override
  Future<void> setJavaScriptMode(JavaScriptMode javaScriptMode) async {}

  @override
  Future<void> setPlatformNavigationDelegate(
    PlatformNavigationDelegate handler,
  ) async {}

  @override
  Future<void> addJavaScriptChannel(
    JavaScriptChannelParams javaScriptChannelParams,
  ) async {}

  @override
  Future<void> loadRequest(LoadRequestParams params) async {}

  @override
  Future<void> runJavaScript(String javaScript) async {
    jsLog.add(javaScript);
  }
}

class _FakeWebViewWidget extends PlatformWebViewWidget {
  _FakeWebViewWidget(super.params) : super.implementation();

  @override
  Widget build(BuildContext context) => const SizedBox.shrink();
}

class _FakeWebViewPlatform extends WebViewPlatform {
  final List<String> jsLog;

  _FakeWebViewPlatform(this.jsLog);

  @override
  PlatformNavigationDelegate createPlatformNavigationDelegate(
    PlatformNavigationDelegateCreationParams params,
  ) =>
      _FakeNavigationDelegate(params);

  @override
  PlatformWebViewController createPlatformWebViewController(
    PlatformWebViewControllerCreationParams params,
  ) =>
      _FakeWebViewController(params, jsLog);

  @override
  PlatformWebViewWidget createPlatformWebViewWidget(
    PlatformWebViewWidgetCreationParams params,
  ) =>
      _FakeWebViewWidget(params);
}

void main() {
  final jsLog = <String>[];

  setUpAll(() {
    WebViewPlatform.instance = _FakeWebViewPlatform(jsLog);
  });

  testWidgets(
    'mounts, updates, and disposes Muscle3DViewerWidget cleanly across 20 consecutive cycles',
    (tester) async {
      jsLog.clear();
      final sw = Stopwatch()..start();
      const presets = CameraPreset3D.values;
      const avatars = BodyAvatarPreset.values;
      final tapped = <String>[];

      for (var cycle = 0; cycle < 20; cycle++) {
        final preset = presets[cycle % presets.length];
        final avatar = avatars[cycle % avatars.length];
        final isBadForm = cycle.isOdd;
        final speed = cycle % 3 == 0 ? 0.25 : (cycle % 3 == 1 ? 0.5 : 1.0);
        final morph = BodyMorphWeights(
          slim: (cycle % 4) * 0.2,
          bodyFat: (cycle % 3) * 0.25,
          muscleMass: (cycle % 5) * 0.2,
        );

        final targetSrc = cycle.isEven
            ? avatar.mannequinAssetPath
            : 'assets/3d_bundled/clips/barbell_bench_press.glb';

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: Muscle3DViewerWidget(
                glbAssetOrUrl: targetSrc,
                muscleColorsMap: const {
                  MuscleMaterialIds.chest: Colors.red,
                  MuscleMaterialIds.shoulders: Colors.orange,
                  MuscleMaterialIds.quads: Colors.green,
                },
                animationName: isBadForm ? 'Anim_BadForm' : 'Anim_GoodForm',
                playbackSpeed: speed,
                cameraPreset: preset,
                avatarPreset: avatar,
                bodyMorph: morph,
                isPlaying: cycle.isEven,
                onMuscleTap: tapped.add,
              ),
            ),
          ),
        );

        expect(find.byType(Muscle3DViewerWidget), findsOneWidget);
        expect(find.text('Đang dựng mô hình 3D...'), findsOneWidget);

        // Let async server startup settle on sample cycles without blocking test zone
        if (cycle == 0 || cycle == 19) {
          await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 30)),
          );
          await tester.pump();
        }

        if (cycle % 2 == 0) {
          await tester.pumpWidget(
            MaterialApp(
              home: Scaffold(
                body: Muscle3DViewerWidget(
                  glbAssetOrUrl: targetSrc,
                  muscleColorsMap: const {
                    MuscleMaterialIds.backLats: Colors.red,
                  },
                  animationName: 'Anim_GoodForm',
                  playbackSpeed: 0.5,
                  cameraPreset: CameraPreset3D.side,
                  avatarPreset: avatar,
                  bodyMorph: const BodyMorphWeights(muscleMass: 0.6),
                  isPlaying: true,
                  onMuscleTap: tapped.add,
                ),
              ),
            ),
          );
        }

        // Unmount completely so Muscle3DViewerWidget.dispose() calls window.vigorDispose()
        await tester.pumpWidget(
          const MaterialApp(home: Scaffold(body: SizedBox.shrink())),
        );
        await tester.pump();
        expect(tester.takeException(), isNull);
      }

      await tester.runAsync(() => Local3DAssetServer.instance.dispose());
      sw.stop();
      expect(sw.elapsedMilliseconds, lessThan(15000));
      expect(
        jsLog.any((s) => s.contains('window.vigorDispose')),
        isTrue,
      );
    },
  );
}
