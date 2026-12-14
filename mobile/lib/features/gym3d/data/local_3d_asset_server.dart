// [OWNER: M2] Local loopback HTTP server phuc vu Three.js viewer & Flutter 3D assets hoan toan offline
import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart' show ByteData, rootBundle;
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

typedef AssetBytesLoader = Future<ByteData> Function(String assetKey);
typedef SupportDirResolver = Future<Directory> Function();

class Local3DAssetServer {
  static final Local3DAssetServer instance = Local3DAssetServer._();

  static const Set<String> _allowedViewerJsFiles = {
    'three.module.min.js',
    'GLTFLoader.js',
    'BufferGeometryUtils.js',
    'OrbitControls.js',
    'RoomEnvironment.js',
  };

  final AssetBytesLoader _loadAsset;
  final SupportDirResolver _resolveSupportDir;

  HttpServer? _server;
  Uri? _baseUri;
  Future<Uri>? _startFuture;

  Local3DAssetServer._()
      : _loadAsset = rootBundle.load,
        _resolveSupportDir = getApplicationSupportDirectory;

  @visibleForTesting
  Local3DAssetServer.forTesting({
    required AssetBytesLoader assetLoader,
    required SupportDirResolver supportDirResolver,
  })  : _loadAsset = assetLoader,
        _resolveSupportDir = supportDirResolver;

  Uri? get baseUri => _baseUri;

  Future<Uri> ensureStarted() {
    final existing = _baseUri;
    if (existing != null && _server != null) {
      return Future<Uri>.value(existing);
    }
    return _startFuture ??= _startInternal();
  }

  Future<Uri> _startInternal() async {
    try {
      final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
      _server = server;
      final uri = Uri(
        scheme: 'http',
        host: '127.0.0.1',
        port: server.port,
      );
      _baseUri = uri;
      server.listen(
        _handleRequest,
        onError: (_) {},
        cancelOnError: false,
      );
      return uri;
    } catch (e) {
      _startFuture = null;
      rethrow;
    }
  }

  String resolveViewerPageUrl() {
    final uri = _baseUri;
    if (uri == null) {
      throw StateError('Local3DAssetServer has not been started.');
    }
    return '${uri.toString()}/viewer.html';
  }

  String resolveGlbHttpUrl(String glbAssetOrUrl) {
    final trimmed = glbAssetOrUrl.trim();
    final uri = _baseUri;
    if (uri == null) {
      throw StateError('Local3DAssetServer has not been started.');
    }
    if (trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
      return trimmed;
    }
    if (trimmed.startsWith('assets/')) {
      return '${uri.toString()}/asset/$trimmed';
    }
    final localPath = trimmed.startsWith('file://')
        ? Uri.parse(trimmed).toFilePath()
        : trimmed;
    return '${uri.toString()}/local-file?path=${Uri.encodeQueryComponent(localPath)}';
  }

  Future<void> _handleRequest(HttpRequest request) async {
    try {
      if (request.method != 'GET' && request.method != 'HEAD') {
        request.response.statusCode = HttpStatus.methodNotAllowed;
        await request.response.close();
        return;
      }

      final rawPath = request.uri.path;
      if (rawPath.contains('..') ||
          rawPath.contains('\\') ||
          rawPath.toLowerCase().contains('%2e')) {
        request.response.statusCode = HttpStatus.forbidden;
        await request.response.close();
        return;
      }

      final segments = request.uri.pathSegments;
      if (segments.any((s) => s == '..' || s == '.' || s.contains('\\') || s.contains('/'))) {
        request.response.statusCode = HttpStatus.forbidden;
        await request.response.close();
        return;
      }

      if (rawPath == '/viewer.html') {
        await _serveAsset(
          request,
          assetKey: 'assets/3d_viewer/viewer.html',
          contentType: 'text/html; charset=utf-8',
          cacheControl: 'no-cache',
        );
        return;
      }

      if (segments.length == 1 && _allowedViewerJsFiles.contains(segments.first)) {
        await _serveAsset(
          request,
          assetKey: 'assets/3d_viewer/${segments.first}',
          contentType: 'application/javascript; charset=utf-8',
          cacheControl: 'public, max-age=86400',
        );
        return;
      }

      if (segments.isNotEmpty && segments.first == 'asset') {
        final assetKey = segments.sublist(1).join('/');
        if (!assetKey.startsWith('assets/3d_bundled/') ||
            !assetKey.toLowerCase().endsWith('.glb')) {
          request.response.statusCode = HttpStatus.forbidden;
          await request.response.close();
          return;
        }
        await _serveAsset(
          request,
          assetKey: assetKey,
          contentType: 'model/gltf-binary',
          cacheControl: 'public, max-age=86400',
        );
        return;
      }

      if (rawPath == '/local-file') {
        await _serveLocalCacheFile(request);
        return;
      }

      request.response.statusCode = HttpStatus.notFound;
      await request.response.close();
    } catch (_) {
      try {
        request.response.statusCode = HttpStatus.internalServerError;
        await request.response.close();
      } catch (_) {}
    }
  }

  Future<void> _serveAsset(
    HttpRequest request, {
    required String assetKey,
    required String contentType,
    required String cacheControl,
  }) async {
    final ByteData data;
    try {
      data = await _loadAsset(assetKey);
    } catch (_) {
      request.response.statusCode = HttpStatus.notFound;
      await request.response.close();
      return;
    }

    final bytes = data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes);
    request.response.statusCode = HttpStatus.ok;
    request.response.headers.set(HttpHeaders.contentTypeHeader, contentType);
    request.response.headers.set(HttpHeaders.cacheControlHeader, cacheControl);
    request.response.headers.set('Access-Control-Allow-Origin', '*');
    request.response.contentLength = bytes.length;
    if (request.method == 'GET') {
      request.response.add(bytes);
    }
    await request.response.close();
  }

  Future<void> _serveLocalCacheFile(HttpRequest request) async {
    final rawFilePath = request.uri.queryParameters['path'];
    if (rawFilePath == null || rawFilePath.trim().isEmpty) {
      request.response.statusCode = HttpStatus.badRequest;
      await request.response.close();
      return;
    }

    final supportDir = await _resolveSupportDir();
    final allowedDir = Directory(p.join(supportDir.path, '3d_assets'));
    final allowedRootPath = p.normalize(allowedDir.absolute.path);
    final candidatePath = p.normalize(File(rawFilePath).absolute.path);

    if (!p.isWithin(allowedRootPath, candidatePath) ||
        !candidatePath.toLowerCase().endsWith('.glb')) {
      request.response.statusCode = HttpStatus.forbidden;
      await request.response.close();
      return;
    }

    final file = File(candidatePath);
    if (!await file.exists()) {
      request.response.statusCode = HttpStatus.notFound;
      await request.response.close();
      return;
    }

    final bytes = await file.readAsBytes();
    request.response.statusCode = HttpStatus.ok;
    request.response.headers.set(HttpHeaders.contentTypeHeader, 'model/gltf-binary');
    request.response.headers.set(HttpHeaders.cacheControlHeader, 'public, max-age=3600');
    request.response.contentLength = bytes.length;
    if (request.method == 'GET') {
      request.response.add(bytes);
    }
    await request.response.close();
  }

  Future<void> dispose() async {
    final server = _server;
    _server = null;
    _baseUri = null;
    _startFuture = null;
    if (server != null) {
      await server.close(force: true);
    }
  }
}
