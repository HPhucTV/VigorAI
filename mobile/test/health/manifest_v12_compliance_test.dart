import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/core/config/feature_flags.dart';

File _resolveRepoFile(String relativeFromMobile) {
  final direct = File(relativeFromMobile);
  if (direct.existsSync()) return direct;
  final fromRoot = File('mobile/$relativeFromMobile');
  if (fromRoot.existsSync()) return fromRoot;
  throw StateError(
    'Cannot locate $relativeFromMobile from ${Directory.current.path}',
  );
}

String _stripXmlComments(String xml) {
  return xml.replaceAll(RegExp(r'<!--[\s\S]*?-->'), '');
}

void main() {
  group('v1.2.0+5 AndroidManifest CH Play compliance', () {
    late String activeManifest;

    setUpAll(() {
      final manifestFile = _resolveRepoFile(
        'android/app/src/main/AndroidManifest.xml',
      );
      activeManifest = _stripXmlComments(manifestFile.readAsStringSync());
    });

    test('declares all 5 active Health Connect & Foreground Service permissions', () {
      const requiredPermissions = <String>[
        'android.permission.health.READ_STEPS',
        'android.permission.health.READ_SLEEP',
        'android.permission.health.READ_ACTIVE_CALORIES_BURNED',
        'android.permission.FOREGROUND_SERVICE',
        'android.permission.FOREGROUND_SERVICE_HEALTH',
      ];

      for (final permission in requiredPermissions) {
        final pattern = RegExp(
          '<uses-permission\\s+[^>]*android:name="${RegExp.escape(permission)}"[^>]*/>',
        );
        expect(
          pattern.hasMatch(activeManifest),
          isTrue,
          reason: 'Missing active permission declaration: $permission',
        );
      }
    });

    test('declares active Health Connect queries, rationale filters, and ViewPermissionUsageActivity', () {
      final queriesBlockMatch = RegExp(
        r'<queries>[\s\S]*?</queries>',
      ).firstMatch(activeManifest);
      expect(queriesBlockMatch, isNotNull, reason: 'Missing active <queries> block');
      final queriesBlock = queriesBlockMatch!.group(0)!;
      expect(
        queriesBlock.contains('com.google.android.apps.healthdata'),
        isTrue,
      );
      expect(
        queriesBlock.contains('androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE'),
        isTrue,
      );

      final mainActivityMatch = RegExp(
        r'<activity\s+[^>]*android:name="\.MainActivity"[\s\S]*?</activity>',
      ).firstMatch(activeManifest);
      expect(mainActivityMatch, isNotNull, reason: 'Missing .MainActivity block');
      final mainActivity = mainActivityMatch!.group(0)!;
      expect(
        mainActivity.contains('androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE'),
        isTrue,
      );
      expect(
        mainActivity.contains('android.intent.action.VIEW_PERMISSION_USAGE'),
        isTrue,
      );
      expect(
        mainActivity.contains('android.intent.category.HEALTH_PERMISSIONS'),
        isTrue,
      );

      final aliasMatch = RegExp(
        r'<activity-alias\s+[^>]*android:name="ViewPermissionUsageActivity"[\s\S]*?</activity-alias>',
      ).firstMatch(activeManifest);
      expect(
        aliasMatch,
        isNotNull,
        reason: 'Missing active ViewPermissionUsageActivity alias',
      );
      final aliasBlock = aliasMatch!.group(0)!;
      expect(aliasBlock.contains('android:targetActivity=".MainActivity"'), isTrue);
      expect(aliasBlock.contains('android:exported="true"'), isTrue);
      expect(
        aliasBlock.contains('android.permission.START_VIEW_PERMISSION_USAGE'),
        isTrue,
      );
      expect(
        aliasBlock.contains('android.intent.action.VIEW_PERMISSION_USAGE'),
        isTrue,
      );
      expect(
        aliasBlock.contains('android.intent.category.HEALTH_PERMISSIONS'),
        isTrue,
      );
    });

    test('declares RestTimerForegroundService and RestTimerActionReceiver safely', () {
      final serviceMatch = RegExp(
        r'<service\s+[^>]*android:name="\.RestTimerForegroundService"[^>]*/>',
      ).firstMatch(activeManifest);
      expect(
        serviceMatch,
        isNotNull,
        reason: 'Missing active RestTimerForegroundService declaration',
      );
      final serviceTag = serviceMatch!.group(0)!;
      expect(serviceTag.contains('android:foregroundServiceType="health"'), isTrue);
      expect(serviceTag.contains('android:exported="false"'), isTrue);

      final receiverMatch = RegExp(
        r'<receiver\s+[^>]*android:name="\.RestTimerActionReceiver"[^>]*/>',
      ).firstMatch(activeManifest);
      expect(
        receiverMatch,
        isNotNull,
        reason: 'Missing active RestTimerActionReceiver declaration',
      );
      expect(receiverMatch!.group(0)!.contains('android:exported="false"'), isTrue);
    });

    test('keeps all 7 forbidden permissions guarded with tools:node="remove"', () {
      const forbiddenPermissions = <String>[
        'android.permission.READ_MEDIA_IMAGES',
        'android.permission.READ_EXTERNAL_STORAGE',
        'android.permission.WRITE_EXTERNAL_STORAGE',
        'android.permission.SCHEDULE_EXACT_ALARM',
        'android.permission.USE_EXACT_ALARM',
        'android.permission.ACCESS_BACKGROUND_LOCATION',
        'android.permission.QUERY_ALL_PACKAGES',
      ];

      for (final permission in forbiddenPermissions) {
        final tags = RegExp(
          '<uses-permission\\s+[^>]*android:name="${RegExp.escape(permission)}"[^>]*/>',
        ).allMatches(activeManifest).map((m) => m.group(0)!).toList();

        expect(
          tags,
          isNotEmpty,
          reason: 'Missing tools:node="remove" guard for $permission',
        );
        for (final tag in tags) {
          expect(
            tag.contains('tools:node="remove"'),
            isTrue,
            reason: 'Forbidden permission $permission must have tools:node="remove"',
          );
        }
      }
    });
  });

  group('v1.2.0+5 release metadata and feature flags', () {
    test('pubspec.yaml sets version to 1.2.0+5', () {
      final pubspec = _resolveRepoFile('pubspec.yaml').readAsStringSync();
      expect(
        RegExp(r'^version:\s*1\.2\.0\+5\s*$', multiLine: true).hasMatch(pubspec),
        isTrue,
        reason: 'Expected pubspec.yaml to contain version: 1.2.0+5',
      );
    });

    test('FeatureFlags default to v1.2.0+5 Production mode', () {
      expect(FeatureFlags.isMvpClosedTesting, isFalse);
      expect(FeatureFlags.enableHealthConnect, isTrue);
    });
  });
}
