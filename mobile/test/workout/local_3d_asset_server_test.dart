// [OWNER: M2] Unit tests cho Local3DAssetServer phuc vu Three.js & Hybrid GLBs offline
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:vigorai_app/features/gym3d/data/local_3d_asset_server.dart';

void main() {
  group('Local3DAssetServer', () {
    late Directory tempSupportDir;
    late Local3DAssetServer server;
    late Uri baseUri;
    late HttpClient client;

    setUp(() async {
      tempSupportDir =
          await Directory.systemTemp.createTemp('vigorai_3d_server_test_');
      final fakeAssets = <String, Uint8List>{
        'assets/3d_viewer/viewer.html':
            Uint8List.fromList(utf8.encode('<html><body>VigorAI</body></html>')),
        'assets/3d_viewer/three.module.min.js':
            Uint8List.fromList(utf8.encode('export const REVISION = "170";')),
        'assets/3d_bundled/base_mannequin.glb':
            Uint8List.fromList(<int>[0x67, 0x6C, 0x54, 0x46, 2, 0, 0, 0]),
        'assets/3d_bundled/clips/barbell_bench_press.glb':
            Uint8List.fromList(<int>[0x67, 0x6C, 0x54, 0x46, 2, 0, 0, 0, 1]),
      };

      server = Local3DAssetServer.forTesting(
        supportDirResolver: () async => tempSupportDir,
        assetLoader: (key) async {
          final bytes = fakeAssets[key];
          if (bytes == null) {
            throw StateError('Missing test asset: $key');
          }
          return ByteData.sublistView(bytes);
        },
      );
      baseUri = await server.ensureStarted();
      client = HttpClient();
    });

    tearDown(() async {
      client.close(force: true);
      await server.dispose();
      if (await tempSupportDir.exists()) {
        await tempSupportDir.delete(recursive: true);
      }
    });

    Future<(int, String?, List<int>)> getRaw(String pathAndQuery) async {
      final req = await client.getUrl(Uri.parse('${baseUri.toString()}$pathAndQuery'));
      final res = await req.close();
      final body = await res.fold<List<int>>([], (acc, chunk) => acc..addAll(chunk));
      return (res.statusCode, res.headers.value(HttpHeaders.contentTypeHeader), body);
    }

    test('serves viewer.html, JS module, and bundled GLBs with proper MIME types', () async {
      final html = await getRaw('/viewer.html');
      expect(html.$1, HttpStatus.ok);
      expect(html.$2, contains('text/html'));
      expect(utf8.decode(html.$3), contains('VigorAI'));

      final js = await getRaw('/three.module.min.js');
      expect(js.$1, HttpStatus.ok);
      expect(js.$2, contains('javascript'));

      final man = await getRaw('/asset/assets/3d_bundled/base_mannequin.glb');
      expect(man.$1, HttpStatus.ok);
      expect(man.$2, 'model/gltf-binary');
      expect(man.$3.take(4), [0x67, 0x6C, 0x54, 0x46]);

      final clipUrl = server.resolveGlbHttpUrl(
        'assets/3d_bundled/clips/barbell_bench_press.glb',
      );
      expect(clipUrl, startsWith('http://127.0.0.1:'));
      final clip = await getRaw(Uri.parse(clipUrl).path);
      expect(clip.$1, HttpStatus.ok);
      expect(clip.$2, 'model/gltf-binary');
    });

    test('blocks directory traversal and non-3d_bundled asset access with 403', () async {
      final trav1 = await getRaw('/asset/assets/3d_bundled/../../pubspec.yaml');
      expect(trav1.$1, HttpStatus.forbidden);

      final trav2 = await getRaw('/asset/assets/3d_bundled/%2e%2e/mock_json/mock_m2_exercises.json');
      expect(trav2.$1, HttpStatus.forbidden);

      final outsideAsset = await getRaw('/asset/assets/mock_json/mock_m2_exercises.json');
      expect(outsideAsset.$1, HttpStatus.forbidden);

      final missingAsset = await getRaw('/asset/assets/3d_bundled/clips/does_not_exist.glb');
      expect(missingAsset.$1, HttpStatus.notFound);
    });

    test('serves cached GLBs inside 3d_assets only and blocks outside paths', () async {
      final cacheDir = Directory(p.join(tempSupportDir.path, '3d_assets'));
      await cacheDir.create(recursive: true);
      final cachedFile = File(p.join(cacheDir.path, 'custom_ex.glb'));
      await cachedFile.writeAsBytes([0x67, 0x6C, 0x54, 0x46], flush: true);

      final outsideFile = File(p.join(tempSupportDir.path, 'secret.glb'));
      await outsideFile.writeAsBytes([1, 2, 3], flush: true);

      final okUrl = server.resolveGlbHttpUrl(cachedFile.uri.toString());
      final okUri = Uri.parse(okUrl);
      final okRes = await getRaw('${okUri.path}?${okUri.query}');
      expect(okRes.$1, HttpStatus.ok);
      expect(okRes.$2, 'model/gltf-binary');

      final blockedRes = await getRaw(
        '/local-file?path=${Uri.encodeQueryComponent(outsideFile.path)}',
      );
      expect(blockedRes.$1, HttpStatus.forbidden);
    });
  });
}
