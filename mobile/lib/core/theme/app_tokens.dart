// [OWNER: M1] Single Source of Truth Design Tokens cho VigorAI (He luoi 8pt + Half-grid 4pt, Zero Magic Numbers)
import 'package:flutter/material.dart';

/// Hệ khoảng cách chuẩn lưới 8pt (bội số của 8) + 1 mức nửa lưới [xs] = 4dp cho micro-spacing.
abstract final class AppSpacing {
  static const double zero = 0.0;
  static const double xs = 4.0; // Half-grid micro: icon-to-label / compact badge
  static const double sm = 8.0; // 1x base unit
  static const double md = 16.0; // 2x: screen gutter & standard card padding
  static const double lg = 24.0; // 3x: section separation & hero card padding
  static const double xl = 32.0; // 4x: major vertical rhythm
  static const double xl2 = 40.0; // 5x: horizontal filter strip height / avatar
  static const double xxl = 48.0; // 6x: Android minimum touch target & CTA height
  static const double xxl2 = 56.0; // 7x: expanded metric block
  static const double xxxl = 64.0; // 8x: AppBar toolbar & hero icon box
  static const double navClearance = 96.0; // 12x: bottom dock clearance

  // Alias ngữ nghĩa
  static const double screenHorizontal = md;
  static const double cardPadding = md;
  static const double cardPaddingLg = lg;
  static const double sectionGap = lg;
  static const double itemGap = md;
  static const double compactGap = sm;
  static const double microGap = xs;
}

/// Bộ EdgeInsets `const` dùng chung giúp tránh magic numbers và giảm cấp phát bộ nhớ.
abstract final class AppInsets {
  static const EdgeInsets zero = EdgeInsets.zero;
  static const EdgeInsets screenH = EdgeInsets.symmetric(horizontal: AppSpacing.md);
  static const EdgeInsets screen = EdgeInsets.all(AppSpacing.md);
  static const EdgeInsets card = EdgeInsets.all(AppSpacing.md);
  static const EdgeInsets cardLg = EdgeInsets.all(AppSpacing.lg);
  static const EdgeInsets compact = EdgeInsets.all(AppSpacing.sm);
  static const EdgeInsets micro = EdgeInsets.all(AppSpacing.xs);
  static const EdgeInsets chip = EdgeInsets.symmetric(
    horizontal: AppSpacing.sm,
    vertical: AppSpacing.xs,
  );
  static const EdgeInsets dialog = EdgeInsets.all(AppSpacing.lg);
  static const EdgeInsets sheet = EdgeInsets.fromLTRB(
    AppSpacing.md,
    AppSpacing.md,
    AppSpacing.md,
    AppSpacing.lg,
  );
  static const EdgeInsets listItem = EdgeInsets.symmetric(
    horizontal: AppSpacing.md,
    vertical: AppSpacing.sm,
  );
}

/// Khoảng đệm `SizedBox` tái sử dụng trực tiếp theo lưới 8pt.
abstract final class AppGaps {
  static const SizedBox h4 = SizedBox(width: AppSpacing.xs);
  static const SizedBox h8 = SizedBox(width: AppSpacing.sm);
  static const SizedBox h16 = SizedBox(width: AppSpacing.md);
  static const SizedBox h24 = SizedBox(width: AppSpacing.lg);

  static const SizedBox v4 = SizedBox(height: AppSpacing.xs);
  static const SizedBox v8 = SizedBox(height: AppSpacing.sm);
  static const SizedBox v16 = SizedBox(height: AppSpacing.md);
  static const SizedBox v24 = SizedBox(height: AppSpacing.lg);
  static const SizedBox v32 = SizedBox(height: AppSpacing.xl);
  static const SizedBox v48 = SizedBox(height: AppSpacing.xxl);
}

/// Hệ bo góc đồng tâm 4 cấp: `R_trong = R_ngoai - padding` (`24 - 16 = 8`, `24 - 8 = 16`).
abstract final class AppRadius {
  static const double sm = 8.0;
  static const double md = 16.0;
  static const double lg = 24.0;
  static const double pill = 999.0;

  static const BorderRadius smAll = BorderRadius.all(Radius.circular(sm));
  static const BorderRadius mdAll = BorderRadius.all(Radius.circular(md));
  static const BorderRadius lgAll = BorderRadius.all(Radius.circular(lg));
  static const BorderRadius pillAll = BorderRadius.all(Radius.circular(pill));
  static const BorderRadius sheetTop = BorderRadius.vertical(
    top: Radius.circular(lg),
  );
}

/// Thang chữ 7 cấp số nguyên cố định (loại bỏ hoàn toàn cỡ lẻ `.5` và magic font sizes).
abstract final class AppTypography {
  static const double micro = 11.0; // Nav labels, chart ticks, compact tags
  static const double label = 12.0; // Badges, chip labels, captions, formulas
  static const double body = 14.0; // Primary body, inputs, primary buttons
  static const double subtitle = 16.0; // Card titles, section subheaders
  static const double title = 18.0; // AppBar title, dialog title, section headers
  static const double headline = 24.0; // KPI readouts, wizard step titles
  static const double display = 32.0; // Hero metric display

  static const List<FontFeature> tabular = [FontFeature.tabularFigures()];
}

/// Kích thước chuẩn phần tử tương tác theo Android Material 3 & 8pt Grid.
abstract final class AppSizes {
  static const double minTouchTarget = 48.0;
  static const double toolbarHeight = 64.0;
  static const double iconSm = 16.0;
  static const double iconMd = 24.0;
  static const double iconLg = 32.0;
  static const double avatarMd = 40.0;
  static const double avatarLg = 48.0;
  static const double strokeHairline = 1.0;
  static const double strokeFocus = 2.0;
}
