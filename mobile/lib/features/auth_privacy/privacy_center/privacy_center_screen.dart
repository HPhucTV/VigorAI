// [OWNER: M1] Trung tam Quyen rieng tu chuyen biet (/profile/privacy, T-M1-14)
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../gym3d/data/asset_cache_manager.dart';
import '../../health/data/health_repository.dart';
import '../../health/steps/presentation/steps_screen.dart';
import '../data/user_fitness_profile.dart';
import '../presentation/auth_controller.dart';
import '../presentation/onboarding_disclaimer_screen.dart';

class PrivacyCenterScreen extends ConsumerStatefulWidget {
  const PrivacyCenterScreen({super.key});

  static const String privacyPolicyUrl =
      'https://vigorai-production.up.railway.app/api/v1/users/privacy-policy';

  @override
  ConsumerState<PrivacyCenterScreen> createState() =>
      _PrivacyCenterScreenState();
}

class _PrivacyCenterScreenState extends ConsumerState<PrivacyCenterScreen> {
  bool _isExporting = false;
  bool _isClearingCache = false;
  int? _cacheSizeBytes;

  @override
  void initState() {
    super.initState();
    _refreshCacheSize();
  }

  Future<void> _refreshCacheSize() async {
    try {
      final bytes =
          await ref.read(assetCacheManagerProvider).getCacheSizeBytes();
      if (mounted) {
        setState(() => _cacheSizeBytes = bytes);
      }
    } catch (_) {
      if (mounted) {
        setState(() => _cacheSizeBytes = 0);
      }
    }
  }

  String _formatCacheSizeMb(int? bytes) {
    if (bytes == null) return 'Đang kiểm tra dung lượng...';
    final mb = bytes / (1024 * 1024);
    return '${mb.toStringAsFixed(2)} MB';
  }

  Future<void> _toggleHealthConnect(bool enable) async {
    final controller = ref.read(healthDashboardProvider.notifier);
    if (enable) {
      final agreed = await showHealthConnectRationaleDialog(context);
      if (!agreed || !mounted) return;
      final ok = await controller.connectHealthConnect();
      if (!mounted) return;
      final state = ref.read(healthDashboardProvider);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            ok
                ? 'Đã kết nối Android Health Connect.'
                : state.healthConnectStatusLabel,
          ),
        ),
      );
    } else {
      await controller.disconnectHealthConnect();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Đã ngắt kết nối Android Health Connect.'),
        ),
      );
    }
  }

  Future<void> _exportUserData() async {
    if (_isExporting) return;
    setState(() => _isExporting = true);
    try {
      final file =
          await ref.read(authControllerProvider.notifier).exportUserDataJson();
      if (!mounted) return;
      if (file == null) {
        final err = ref.read(authControllerProvider).errorMessage;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(err ?? 'Không thể xuất dữ liệu cá nhân lúc này.'),
          ),
        );
        return;
      }
      final jsonContent = await file.readAsString();
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (dialogCtx) => VigorAdaptiveTheme(
          child: AlertDialog(
            title: const Text('Đã xuất dữ liệu JSON'),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Bản sao dữ liệu cá nhân của bạn đã được lưu tại:',
                    style: TextStyle(fontSize: AppTypography.body),
                  ),
                  AppGaps.v8,
                  SelectableText(
                    file.path,
                    style: const TextStyle(
                      fontSize: AppTypography.label,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () async {
                  await Clipboard.setData(ClipboardData(text: jsonContent));
                  if (!dialogCtx.mounted) return;
                  Navigator.of(dialogCtx).pop();
                  if (!mounted) return;
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text('Đã sao chép nội dung JSON vào bộ nhớ tạm.'),
                    ),
                  );
                },
                child: const Text('Sao chép JSON'),
              ),
              FilledButton(
                onPressed: () => Navigator.of(dialogCtx).pop(),
                child: const Text('Đóng'),
              ),
            ],
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Xuất dữ liệu thất bại: $e')),
      );
    } finally {
      if (mounted) setState(() => _isExporting = false);
    }
  }

  Future<void> _confirmClear3dCache() async {
    if (_isClearingCache) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogCtx) => VigorAdaptiveTheme(
        child: AlertDialog(
          title: const Text('Xóa bộ nhớ đệm 3D?'),
          content: Text(
            'Dung lượng mô hình 3D đã tải về: ${_formatCacheSizeMb(_cacheSizeBytes)}.\n\n'
            'Các mô hình mặc định đi kèm ứng dụng vẫn được giữ lại; '
            'mô hình mở rộng sẽ được tải lại khi bạn mở bài tập.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogCtx).pop(false),
              child: const Text('Hủy'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(dialogCtx).pop(true),
              child: const Text('Xóa đệm'),
            ),
          ],
        ),
      ),
    );
    if (confirmed != true) return;
    setState(() => _isClearingCache = true);
    try {
      await ref.read(assetCacheManagerProvider).clearAllCachedAssets();
      await _refreshCacheSize();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Đã xóa bộ nhớ đệm 3D thành công.')),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không thể xóa bộ nhớ đệm 3D: $e')),
      );
    } finally {
      if (mounted) setState(() => _isClearingCache = false);
    }
  }

  Future<void> _showMedicalDisclaimerDialog() async {
    await showDialog<void>(
      context: context,
      builder: (dialogCtx) => VigorAdaptiveTheme(
        child: AlertDialog(
          title: const Text('Miễn trừ Trách nhiệm Y tế'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  OnboardingDisclaimerScreen.medicalDisclaimerText,
                  style: TextStyle(fontSize: AppTypography.body, height: 1.4),
                ),
                AppGaps.v8,
                Text(
                  OnboardingDisclaimerScreen.formulaCitationText,
                  style: TextStyle(
                    fontSize: AppTypography.label,
                    fontStyle: FontStyle.italic,
                    color: AppColors.secondaryText(dialogCtx),
                  ),
                ),
              ],
            ),
          ),
          actions: [
            FilledButton(
              onPressed: () => Navigator.of(dialogCtx).pop(),
              child: const Text('Đã hiểu'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _confirmDeleteAccount() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogCtx) => VigorAdaptiveTheme(
        child: AlertDialog(
          title: const Text('Xóa vĩnh viễn tài khoản?'),
          content: const Text(
            'Hành động này sẽ xóa toàn bộ dữ liệu trên máy chủ VigorAI '
            'và toàn bộ dữ liệu trên thiết bị này. Không thể khôi phục sau khi xóa.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogCtx).pop(false),
              child: const Text('Hủy'),
            ),
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.warningRed,
              ),
              onPressed: () => Navigator.of(dialogCtx).pop(true),
              child: const Text('Xác nhận Xóa'),
            ),
          ],
        ),
      ),
    );

    if (confirmed != true) return;
    final deleted =
        await ref.read(authControllerProvider.notifier).deleteAccount();
    if (deleted) {
      await ref.read(userFitnessProfileProvider.notifier).clearProfile();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Tài khoản và toàn bộ dữ liệu đã được xóa vĩnh viễn.'),
        ),
      );
      context.go('/onboarding');
    } else {
      if (!mounted) return;
      final err = ref.read(authControllerProvider).errorMessage;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(err ?? 'Xóa tài khoản thất bại.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);
    final healthState = ref.watch(healthDashboardProvider);
    final primaryColor = Theme.of(context).colorScheme.primary;

    return Scaffold(
      appBar: AppBar(title: const Text('Trung tâm Quyền riêng tư')),
      body: ListView(
        padding: AppInsets.screen,
        children: [
          // 1. Android Health Connect
          Card(
            child: Padding(
              padding: AppInsets.card,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SwitchListTile(
                    key: const Key('privacy_hc_switch'),
                    contentPadding: EdgeInsets.zero,
                    secondary: const Icon(
                      Icons.health_and_safety_outlined,
                      color: AppColors.stepTeal,
                    ),
                    title: const Text(
                      'Kết nối Android Health Connect',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: Text(healthState.healthConnectStatusLabel),
                    value: healthState.healthConnectConnected,
                    onChanged: healthState.isSyncingHealthConnect
                        ? null
                        : _toggleHealthConnect,
                  ),
                  const Divider(height: 1),
                  AppGaps.v8,
                  Text(
                    'Cách thu hồi quyền trên hệ thống Android: '
                    'Cài đặt → Ứng dụng → Health Connect → Quyền ứng dụng → VigorAI.',
                    style: TextStyle(
                      fontSize: AppTypography.label,
                      color: AppColors.secondaryText(context),
                      height: 1.4,
                    ),
                  ),
                ],
              ),
            ),
          ),
          AppGaps.v16,

          // 2. Xuat du lieu & Bo nho dem 3D
          Card(
            child: Column(
              children: [
                ListTile(
                  key: const Key('privacy_export_json_tile'),
                  leading: Icon(Icons.download_outlined, color: primaryColor),
                  title: const Text('Xuất dữ liệu cá nhân (JSON)'),
                  subtitle: const Text(
                    'Tải bản sao hồ sơ sức khỏe & nhật ký tập luyện',
                  ),
                  trailing: _isExporting
                      ? const SizedBox(
                          width: AppSpacing.md,
                          height: AppSpacing.md,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : null,
                  onTap: _isExporting ? null : _exportUserData,
                ),
                const Divider(height: 1),
                ListTile(
                  key: const Key('privacy_clear_cache_tile'),
                  leading: const Icon(Icons.cleaning_services_outlined),
                  title: const Text('Xóa bộ nhớ đệm 3D'),
                  subtitle: Text(
                    'Dung lượng hiện tại: ${_formatCacheSizeMb(_cacheSizeBytes)}',
                  ),
                  trailing: _isClearingCache
                      ? const SizedBox(
                          width: AppSpacing.md,
                          height: AppSpacing.md,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : null,
                  onTap: _isClearingCache ? null : _confirmClear3dCache,
                ),
              ],
            ),
          ),
          AppGaps.v16,

          // 3. Phap ly & Chinh sach quyen rieng tu
          Card(
            child: Column(
              children: [
                ListTile(
                  key: const Key('privacy_disclaimer_tile'),
                  leading: const Icon(Icons.medical_information_outlined),
                  title: const Text('Xem Miễn trừ Y tế'),
                  subtitle: const Text(
                    'Mifflin-St Jeor · Epley/Brzycki · WHO Asia-Pacific',
                  ),
                  onTap: _showMedicalDisclaimerDialog,
                ),
                const Divider(height: 1),
                ListTile(
                  key: const Key('privacy_policy_tile'),
                  leading: const Icon(Icons.policy_outlined),
                  title: const Text('Chính sách Quyền riêng tư'),
                  subtitle: const Text(
                    PrivacyCenterScreen.privacyPolicyUrl,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  trailing: IconButton(
                    tooltip: 'Sao chép liên kết',
                    onPressed: () async {
                      await Clipboard.setData(
                        const ClipboardData(
                          text: PrivacyCenterScreen.privacyPolicyUrl,
                        ),
                      );
                      if (!context.mounted) return;
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text('Đã sao chép liên kết chính sách.'),
                        ),
                      );
                    },
                    icon: const Icon(Icons.copy_outlined),
                  ),
                ),
              ],
            ),
          ),
          AppGaps.v16,

          // 4. Xoa tai khoan & toan bo du lieu
          Card(
            color: AppColors.tintedSurface(context, AppColors.warningRed),
            child: Padding(
              padding: AppInsets.card,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Row(
                    children: [
                      Icon(
                        Icons.delete_forever_outlined,
                        color: AppColors.warningRed,
                      ),
                      AppGaps.h8,
                      Expanded(
                        child: Text(
                          'Xóa tài khoản & Toàn bộ dữ liệu',
                          style: TextStyle(
                            fontSize: AppTypography.subtitle,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ),
                  AppGaps.v8,
                  Text(
                    'Xóa vĩnh viễn tài khoản, hồ sơ sức khỏe, nhật ký tập luyện và dữ liệu lưu trên thiết bị.',
                    style: TextStyle(
                      fontSize: AppTypography.label,
                      color: AppColors.secondaryText(context),
                    ),
                  ),
                  AppGaps.v16,
                  FilledButton.icon(
                    key: const Key('privacy_delete_account_button'),
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.warningRed,
                    ),
                    onPressed: authState.isLoading ? null : _confirmDeleteAccount,
                    icon: const Icon(Icons.delete_forever_outlined),
                    label: const Text('Xóa vĩnh viễn tài khoản'),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
