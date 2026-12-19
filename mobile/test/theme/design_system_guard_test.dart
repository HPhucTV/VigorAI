import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:vigorai_app/core/theme/app_theme.dart';

Directory _resolveLibDir() {
  if (Directory('lib').existsSync()) return Directory('lib');
  if (Directory('mobile/lib').existsSync()) return Directory('mobile/lib');
  throw StateError('Cannot locate Flutter lib directory from ${Directory.current.path}');
}

bool _isValidSpacingNumber(double value) {
  if (value == 0 || value == 4) return true;
  return value % 8 == 0;
}

/// Extracts balanced argument list starting right after the opening `(`.
String _extractParenBlock(String source, int openParenIndex) {
  var depth = 0;
  for (var i = openParenIndex; i < source.length; i++) {
    final ch = source[i];
    if (ch == '(') {
      depth++;
    } else if (ch == ')') {
      depth--;
      if (depth == 0) {
        return source.substring(openParenIndex + 1, i);
      }
    }
  }
  return '';
}

void main() {
  group('Design System Token Scale (8pt Grid + 4pt Half-Grid)', () {
    test('AppSpacing tokens strictly follow 4pt + 8pt progression', () {
      const spacings = <String, double>{
        'zero': AppSpacing.zero,
        'xs': AppSpacing.xs,
        'sm': AppSpacing.sm,
        'md': AppSpacing.md,
        'lg': AppSpacing.lg,
        'xl': AppSpacing.xl,
        'xl2': AppSpacing.xl2,
        'xxl': AppSpacing.xxl,
        'xxl2': AppSpacing.xxl2,
        'xxxl': AppSpacing.xxxl,
        'navClearance': AppSpacing.navClearance,
      };
      for (final entry in spacings.entries) {
        expect(
          _isValidSpacingNumber(entry.value),
          isTrue,
          reason: '${entry.key}=${entry.value} must be 0, 4, or multiple of 8',
        );
      }
      expect(AppSpacing.xs, 4.0);
      expect(AppSpacing.sm, 8.0);
      expect(AppSpacing.md, 16.0);
      expect(AppSpacing.lg, 24.0);
      expect(AppSpacing.xl, 32.0);
      expect(AppSpacing.xl2, 40.0);
      expect(AppSpacing.xxl, 48.0);
      expect(AppSpacing.xxl2, 56.0);
      expect(AppSpacing.xxxl, 64.0);
      expect(AppSpacing.navClearance, 96.0);
    });

    test('AppRadius tokens stay locked to 4 fixed values', () {
      expect(AppRadius.sm, 8.0);
      expect(AppRadius.md, 16.0);
      expect(AppRadius.lg, 24.0);
      expect(AppRadius.pill, 999.0);
    });

    test('AppTypography tokens follow the 7-tier scale with no .5 or odd sizes', () {
      const tiers = <double>[
        AppTypography.micro,
        AppTypography.label,
        AppTypography.body,
        AppTypography.subtitle,
        AppTypography.title,
        AppTypography.headline,
        AppTypography.display,
      ];
      expect(tiers, equals(<double>[11.0, 12.0, 14.0, 16.0, 18.0, 24.0, 32.0]));
    });

    test('AppSizes touch targets & bar dimensions adhere to 8pt grid', () {
      expect(AppSizes.minTouchTarget, 48.0);
      expect(AppSizes.toolbarHeight, 64.0);
      expect(AppSizes.iconSm, 16.0);
      expect(AppSizes.iconMd, 24.0);
      expect(AppSizes.iconLg, 32.0);
      expect(AppSizes.avatarMd, 40.0);
      expect(AppSizes.avatarLg, 48.0);
    });
  });

  group('Codebase Design System & Anti-AI-Slop Guard', () {
    final libDir = _resolveLibDir();
    final dartFiles = libDir
        .listSync(recursive: true)
        .whereType<File>()
        .where((f) {
          final p = f.path.replaceAll('\\', '/');
          return p.endsWith('.dart') &&
              !p.endsWith('.g.dart') &&
              !p.endsWith('.freezed.dart');
        })
        .toList()
      ..sort((a, b) => a.path.compareTo(b.path));

    test('All EdgeInsets & SizedBox spacing literals obey 8pt / 4pt grid', () {
      final edgeInsetsRegex = RegExp(r'EdgeInsets\.(?:all|symmetric|fromLTRB|only)\(');
      final sizedBoxRegex = RegExp(r'SizedBox\(');
      final bareNumberRegex = RegExp(r'(?<![A-Za-z0-9_.\-])(\d+(?:\.\d+)?)(?![A-Za-z0-9_])');
      final namedAxisRegex = RegExp(r'(?:width|height)\s*:\s*(\d+(?:\.\d+)?)(?=\s*[,\)])');

      final violations = <String>[];

      for (final file in dartFiles) {
        final content = file.readAsStringSync();
        final relPath = file.path.replaceAll('\\', '/');

        for (final match in edgeInsetsRegex.allMatches(content)) {
          final block = _extractParenBlock(content, match.end - 1);
          for (final numMatch in bareNumberRegex.allMatches(block)) {
            final value = double.tryParse(numMatch.group(1)!);
            if (value != null && !_isValidSpacingNumber(value)) {
              final line = content.substring(0, match.start).split('\n').length;
              violations.add('$relPath:$line EdgeInsets literal $value');
            }
          }
        }

        for (final match in sizedBoxRegex.allMatches(content)) {
          final block = _extractParenBlock(content, match.end - 1);
          // Only inspect constructor arguments before child: so child widgets don't pollute check
          final childIdx = block.indexOf('child:');
          final ownArgs = childIdx >= 0 ? block.substring(0, childIdx) : block;
          for (final axisMatch in namedAxisRegex.allMatches(ownArgs)) {
            final value = double.tryParse(axisMatch.group(1)!);
            if (value != null && value <= 96 && !_isValidSpacingNumber(value)) {
              final line = content.substring(0, match.start).split('\n').length;
              violations.add('$relPath:$line SizedBox literal $value');
            }
          }
        }
      }

      expect(
        violations,
        isEmpty,
        reason: 'Found off-grid spacing literals:\n${violations.join('\n')}',
      );
    });

    test('All BorderRadius.circular literals stay in {0, 8, 16, 24, 999}', () {
      final radiusRegex = RegExp(r'BorderRadius\.circular\(\s*(\d+(?:\.\d+)?)\s*\)');
      final allowedRadii = <double>{0, 8, 16, 24, 999};
      final violations = <String>[];

      for (final file in dartFiles) {
        final content = file.readAsStringSync();
        final relPath = file.path.replaceAll('\\', '/');
        for (final match in radiusRegex.allMatches(content)) {
          final value = double.tryParse(match.group(1)!);
          if (value != null && !allowedRadii.contains(value)) {
            final line = content.substring(0, match.start).split('\n').length;
            violations.add('$relPath:$line BorderRadius.circular($value)');
          }
        }
      }

      expect(
        violations,
        isEmpty,
        reason: 'Found arbitrary BorderRadius literals:\n${violations.join('\n')}',
      );
    });

    test('All literal fontSize declarations stay within the 7-tier scale', () {
      final fontSizeRegex = RegExp(r'fontSize\s*:\s*(\d+(?:\.\d+)?)');
      final allowedSizes = <double>{11, 12, 14, 16, 18, 24, 32};
      final violations = <String>[];

      for (final file in dartFiles) {
        final content = file.readAsStringSync();
        final relPath = file.path.replaceAll('\\', '/');
        for (final match in fontSizeRegex.allMatches(content)) {
          final value = double.tryParse(match.group(1)!);
          if (value != null && !allowedSizes.contains(value)) {
            final line = content.substring(0, match.start).split('\n').length;
            violations.add('$relPath:$line fontSize: $value');
          }
        }
      }

      expect(
        violations,
        isEmpty,
        reason: 'Found arbitrary fontSize literals:\n${violations.join('\n')}',
      );
    });

    test('Zero raw Color(0x...) literals outside lib/core/theme/', () {
      final colorHexRegex = RegExp(r'Color\(0x[0-9A-Fa-f]+\)');
      final violations = <String>[];

      for (final file in dartFiles) {
        final relPath = file.path.replaceAll('\\', '/');
        if (relPath.contains('/core/theme/') || relPath.startsWith('lib/core/theme/')) {
          continue;
        }
        final content = file.readAsStringSync();
        for (final match in colorHexRegex.allMatches(content)) {
          final line = content.substring(0, match.start).split('\n').length;
          violations.add('$relPath:$line ${match.group(0)}');
        }
      }

      expect(
        violations,
        isEmpty,
        reason: 'Raw hex colors must live in AppColors:\n${violations.join('\n')}',
      );
    });

    test('Zero generic AI-slop Icons.auto_awesome icons in UI', () {
      final iconRegex = RegExp(r'Icons\.auto_awesome(?:_outlined)?\b');
      final violations = <String>[];

      for (final file in dartFiles) {
        final relPath = file.path.replaceAll('\\', '/');
        final content = file.readAsStringSync();
        for (final match in iconRegex.allMatches(content)) {
          final line = content.substring(0, match.start).split('\n').length;
          violations.add('$relPath:$line ${match.group(0)}');
        }
      }

      expect(
        violations,
        isEmpty,
        reason: 'Replace generic AI sparkle icons with domain icons:\n${violations.join('\n')}',
      );
    });
  });
}
