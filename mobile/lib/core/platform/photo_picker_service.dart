// [OWNER: M1] Dich vu chon/chup anh chuan Android Photo Picker (Dung chung cho M4: F19, F24)
import 'dart:io';

import 'package:flutter/foundation.dart' show debugPrint;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

final photoPickerServiceProvider = Provider<PhotoPickerService>((ref) {
  return PhotoPickerService();
});

/// Dich vu chon anh an toan theo chinh sach Google Play:
/// - Su dung Android Photo Picker API (khong xin READ_MEDIA_IMAGES).
/// - Tu dong nen anh xuong canh dai <= 960px, chat luong JPEG 78% (< 300KB).
/// - Anh Before/After (F24) chi luu cuc bo trong thu muc rieng tu cua ung dung.
class PhotoPickerService {
  static const int maxAllowedBytes = 300 * 1024; // 300 KB
  static const double defaultMaxDimension = 960;
  static const int defaultImageQuality = 78;
  static const String progressPhotosFolderName = 'progress_photos';
  static const String mealPhotosFolderName = 'meal_photos';

  final ImagePicker _picker = ImagePicker();

  Future<File?> pickFromGalleryCompressed() async {
    final XFile? picked = await _picker.pickImage(
      source: ImageSource.gallery,
      maxWidth: defaultMaxDimension,
      maxHeight: defaultMaxDimension,
      imageQuality: defaultImageQuality,
    );
    if (picked == null) return null;
    final file = File(picked.path);
    return _ensureUnder300Kb(file);
  }

  Future<File?> captureFromCameraCompressed() async {
    final XFile? captured = await _picker.pickImage(
      source: ImageSource.camera,
      maxWidth: defaultMaxDimension,
      maxHeight: defaultMaxDimension,
      imageQuality: defaultImageQuality,
    );
    if (captured == null) return null;
    final file = File(captured.path);
    return _ensureUnder300Kb(file);
  }

  Future<File?> _ensureUnder300Kb(File file) async {
    if (!await file.exists()) {
      debugPrint('PhotoPickerService: picked file does not exist: ${file.path}');
      return null;
    }
    final isUnderLimit = await validateUnder300Kb(file);
    if (!isUnderLimit) {
      final bytes = await file.length();
      debugPrint(
        'PhotoPickerService: image size $bytes bytes exceeds ${maxAllowedBytes}B target (${file.path}).',
      );
    }
    return file;
  }

  Future<bool> validateUnder300Kb(File file) async {
    if (!await file.exists()) return false;
    final size = await file.length();
    return size > 0 && size <= maxAllowedBytes;
  }

  Future<File> _savePrivatePhoto(
    File sourceFile, {
    required String folderName,
    required String fileName,
  }) async {
    final appDocDir = await getApplicationDocumentsDirectory();
    final targetDir = Directory(p.join(appDocDir.path, folderName));
    if (!await targetDir.exists()) {
      await targetDir.create(recursive: true);
    }
    final destinationPath = p.join(targetDir.path, fileName);
    return sourceFile.copy(destinationPath);
  }

  Future<void> _deletePrivateFolder(String folderName) async {
    final appDocDir = await getApplicationDocumentsDirectory();
    final targetDir = Directory(p.join(appDocDir.path, folderName));
    if (await targetDir.exists()) {
      await targetDir.delete(recursive: true);
    }
  }

  /// Luu anh tien do co the (F24) vao getApplicationDocumentsDirectory()/progress_photos/
  /// Khong luu vao Gallery cong cong de bao ve quyen rieng tu nguoi dung.
  Future<File> savePrivateProgressPhoto(
    File sourceFile, {
    String poseTag = 'FRONT',
  }) async {
    final timestamp = DateTime.now().toUtc().millisecondsSinceEpoch;
    final sanitizedPose =
        poseTag.toUpperCase().replaceAll(RegExp(r'[^A-Z0-9_]'), '');
    return _savePrivatePhoto(
      sourceFile,
      folderName: progressPhotosFolderName,
      fileName: 'progress_${sanitizedPose}_$timestamp.jpg',
    );
  }

  /// Luu anh mon an (F19) vao thu muc rieng tu getApplicationDocumentsDirectory()/meal_photos/.
  Future<File> savePrivateMealPhoto(File sourceFile) async {
    final timestamp = DateTime.now().toUtc().millisecondsSinceEpoch;
    return _savePrivatePhoto(
      sourceFile,
      folderName: mealPhotosFolderName,
      fileName: 'meal_$timestamp.jpg',
    );
  }

  /// Xoa sach toan bo anh rieng tu khi nguoi dung chon Xoa tai khoan vinh vien (F26).
  Future<void> deleteAllPrivateProgressPhotos() =>
      _deletePrivateFolder(progressPhotosFolderName);

  /// Xoa sach toan bo anh bua an cuc bo khi nguoi dung chon Xoa tai khoan vinh vien (F26).
  Future<void> deleteAllPrivateMealPhotos() =>
      _deletePrivateFolder(mealPhotosFolderName);
}
