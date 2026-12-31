// [OWNER: M1/M4] Bộ ước tính Calo & Macro tiếng Việt offline / fallback khi chưa kết nối backend mới
import '../../nutrition/data/offline_food_catalog.dart';

class LocalFoodCatalogEntry {
  final String classCode;
  final String nameVi;
  final double kcalPer100g;
  final double proteinPer100g;
  final double carbsPer100g;
  final double fatPer100g;
  final double defaultServingG;
  final bool isBeverage;
  final String category; // FOOD | DRINK | INGREDIENT
  final List<String> aliases;

  const LocalFoodCatalogEntry({
    required this.classCode,
    required this.nameVi,
    required this.kcalPer100g,
    required this.proteinPer100g,
    required this.carbsPer100g,
    required this.fatPer100g,
    required this.defaultServingG,
    this.isBeverage = false,
    this.category = 'FOOD',
    this.aliases = const [],
  });

  String get unitLabel => isBeverage ? 'ml' : 'g';

  Map<String, dynamic> toJson() => {
        'class_code': classCode,
        'name_vi': nameVi,
        'kcal_per_100g': kcalPer100g,
        'protein_per_100g': proteinPer100g,
        'carbs_per_100g': carbsPer100g,
        'fat_per_100g': fatPer100g,
        'default_serving_g': defaultServingG,
        'unit_label': unitLabel,
        'category': category,
      };
}

class LocalFoodTextEstimator {
  LocalFoodTextEstimator._();

  static const _extraEntries = <LocalFoodCatalogEntry>[
    LocalFoodCatalogEntry(
      classCode: 'BANH_MI_THIT',
      nameVi: 'Bánh mì thịt nguội',
      kcalPer100g: 235,
      proteinPer100g: 10.2,
      carbsPer100g: 32.0,
      fatPer100g: 7.2,
      defaultServingG: 180,
      aliases: ['banh mi thit', 'banh mi'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'BUN_BO_HUE',
      nameVi: 'Bún bò Huế',
      kcalPer100g: 108,
      proteinPer100g: 6.8,
      carbsPer100g: 13.5,
      fatPer100g: 3.0,
      defaultServingG: 480,
      aliases: ['bun bo hue', 'bun bo'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'COM_CHIEN',
      nameVi: 'Cơm chiên / Cơm rang',
      kcalPer100g: 168,
      proteinPer100g: 5.8,
      carbsPer100g: 24.5,
      fatPer100g: 5.2,
      defaultServingG: 300,
      aliases: ['com chien', 'com rang'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'XOI_MAN',
      nameVi: 'Xôi / Xôi mặn',
      kcalPer100g: 215,
      proteinPer100g: 5.5,
      carbsPer100g: 37.0,
      fatPer100g: 5.0,
      defaultServingG: 220,
      aliases: ['xoi man', 'xoi'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'DRINK_ENERGY',
      nameVi: 'Nước tăng lực (Sting / ABBEN / Red Bull / Warrior)',
      kcalPer100g: 73,
      proteinPer100g: 0.0,
      carbsPer100g: 18.0,
      fatPer100g: 0.0,
      defaultServingG: 330,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['sting', 'abben', 'red bull', 'warrior', 'number 1', 'monster', 'tang luc'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'DRINK_COLA',
      nameVi: 'Nước ngọt Cola (Coca-Cola / Pepsi)',
      kcalPer100g: 42,
      proteinPer100g: 0.0,
      carbsPer100g: 10.6,
      fatPer100g: 0.0,
      defaultServingG: 330,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['coca cola', 'coca', 'pepsi', 'coke', 'nuoc ngot'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'DRINK_CITRUS_SODA',
      nameVi: 'Nước ngọt có gas (7Up / Sprite / Mirinda / Fanta)',
      kcalPer100g: 41,
      proteinPer100g: 0.0,
      carbsPer100g: 10.4,
      fatPer100g: 0.0,
      defaultServingG: 320,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['7up', 'sprite', 'mirinda', 'fanta', 'mountain dew'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'DRINK_BOTTLED_TEA',
      nameVi: 'Trà đóng chai (Tea+ / C2 / Không Độ / Boncha / Cozy)',
      kcalPer100g: 20.5,
      proteinPer100g: 0.0,
      carbsPer100g: 5.0,
      fatPer100g: 0.0,
      defaultServingG: 450,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['khong do', 'cozy', 'tea plus', 'c2', 'boncha', 'o long', 'tra xanh', 'tra dong chai'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'DRINK_MINERAL_WATER',
      nameVi: 'Nước suối / Nước khoáng (Aquafina / LaVie / Dasani)',
      kcalPer100g: 0,
      proteinPer100g: 0.0,
      carbsPer100g: 0.0,
      fatPer100g: 0.0,
      defaultServingG: 500,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['nuoc loc', 'nuoc suoi', 'nuoc khoang', 'aquafina', 'lavie', 'dasani'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_MILK_TEA',
      nameVi: 'Trà sữa trân châu / Trà sữa truyền thống',
      kcalPer100g: 68,
      proteinPer100g: 1.1,
      carbsPer100g: 12.2,
      fatPer100g: 1.7,
      defaultServingG: 450,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['tra sua tran chau', 'tra sua'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_MILK_COFFEE',
      nameVi: 'Cà phê sữa đá / Bạc xỉu',
      kcalPer100g: 62,
      proteinPer100g: 1.8,
      carbsPer100g: 10.2,
      fatPer100g: 1.6,
      defaultServingG: 250,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['ca phe sua da', 'ca phe sua', 'cafe sua', 'bac xiu'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_BLACK_COFFEE',
      nameVi: 'Cà phê đen / Americano không đường',
      kcalPer100g: 5,
      proteinPer100g: 0.3,
      carbsPer100g: 0.5,
      fatPer100g: 0.0,
      defaultServingG: 200,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['ca phe den', 'cafe den', 'americano', 'espresso'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_FRESH_MILK_UNSWEET',
      nameVi: 'Sữa tươi không đường',
      kcalPer100g: 61,
      proteinPer100g: 3.2,
      carbsPer100g: 4.8,
      fatPer100g: 3.3,
      defaultServingG: 220,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['sua tuoi khong duong'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_FRESH_MILK_SWEET',
      nameVi: 'Sữa tươi có đường',
      kcalPer100g: 74,
      proteinPer100g: 3.0,
      carbsPer100g: 8.2,
      fatPer100g: 3.2,
      defaultServingG: 220,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['sua tuoi co duong', 'sua tuoi'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_ORANGE_JUICE',
      nameVi: 'Nước cam vắt / Nước ép cam',
      kcalPer100g: 45,
      proteinPer100g: 0.7,
      carbsPer100g: 10.4,
      fatPer100g: 0.2,
      defaultServingG: 250,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['nuoc cam vat', 'nuoc ep cam', 'nuoc cam'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_LEMON_TEA',
      nameVi: 'Trà chanh / Trà tắc / Trà đào',
      kcalPer100g: 36,
      proteinPer100g: 0.1,
      carbsPer100g: 8.8,
      fatPer100g: 0.0,
      defaultServingG: 450,
      isBeverage: true,
      category: 'DRINK',
      aliases: ['tra chanh', 'tra tac', 'tra dao'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_COOKING_OIL',
      nameVi: 'Dầu ăn / Dầu ô liu',
      kcalPer100g: 884,
      proteinPer100g: 0.0,
      carbsPer100g: 0.0,
      fatPer100g: 100.0,
      defaultServingG: 10,
      category: 'INGREDIENT',
      aliases: ['dau o liu', 'dau olive', 'dau an'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_SUGAR',
      nameVi: 'Đường trắng / Đường nâu',
      kcalPer100g: 387,
      proteinPer100g: 0.0,
      carbsPer100g: 99.8,
      fatPer100g: 0.0,
      defaultServingG: 10,
      category: 'INGREDIENT',
      aliases: ['duong trang', 'duong nau', 'duong'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_CONDENSED_MILK',
      nameVi: 'Sữa đặc có đường',
      kcalPer100g: 321,
      proteinPer100g: 7.9,
      carbsPer100g: 54.4,
      fatPer100g: 8.7,
      defaultServingG: 20,
      category: 'INGREDIENT',
      aliases: ['sua dac co duong', 'sua dac'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_TAPIOCA_PEARLS',
      nameVi: 'Trân châu đen / trắng',
      kcalPer100g: 250,
      proteinPer100g: 0.5,
      carbsPer100g: 60.0,
      fatPer100g: 0.2,
      defaultServingG: 50,
      category: 'INGREDIENT',
      aliases: ['tran chau den', 'tran chau trang', 'tran chau'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_CHEESE',
      nameVi: 'Phô mai / Kem cheese',
      kcalPer100g: 330,
      proteinPer100g: 18.0,
      carbsPer100g: 2.5,
      fatPer100g: 27.0,
      defaultServingG: 25,
      category: 'INGREDIENT',
      aliases: ['pho mai', 'kem cheese', 'cheese'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_PORK_RIBS',
      nameVi: 'Sườn heo nướng / chiên',
      kcalPer100g: 265,
      proteinPer100g: 22.0,
      carbsPer100g: 3.0,
      fatPer100g: 18.0,
      defaultServingG: 140,
      category: 'INGREDIENT',
      aliases: ['suon heo nuong', 'suon nuong', 'suon'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_CHA_LUA',
      nameVi: 'Chả lụa / Giò chả / Thịt nguội',
      kcalPer100g: 220,
      proteinPer100g: 18.0,
      carbsPer100g: 3.0,
      fatPer100g: 15.0,
      defaultServingG: 60,
      category: 'INGREDIENT',
      aliases: ['cha lua', 'gio cha', 'thit nguoi'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_RICE_NOODLES',
      nameVi: 'Bún tươi / Bánh phở tươi',
      kcalPer100g: 110,
      proteinPer100g: 2.0,
      carbsPer100g: 25.0,
      fatPer100g: 0.2,
      defaultServingG: 180,
      category: 'INGREDIENT',
      aliases: ['bun tuoi', 'banh pho tuoi', 'banh pho'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_BEEF_LEAN',
      nameVi: 'Thịt bò nạc thăn',
      kcalPer100g: 180,
      proteinPer100g: 27.0,
      carbsPer100g: 0.0,
      fatPer100g: 7.5,
      defaultServingG: 150,
      category: 'INGREDIENT',
      aliases: ['thit bo nac', 'thit bo'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'ING_GREEN_VEG',
      nameVi: 'Rau xanh luộc / Cải ngọt / Cải thìa',
      kcalPer100g: 24,
      proteinPer100g: 2.1,
      carbsPer100g: 3.8,
      fatPer100g: 0.3,
      defaultServingG: 120,
      category: 'INGREDIENT',
      aliases: ['rau xanh', 'rau luoc', 'cai ngot', 'cai thia'],
    ),
    LocalFoodCatalogEntry(
      classCode: 'RAU_MUONG_XAO',
      nameVi: 'Rau muống xào tỏi',
      kcalPer100g: 68,
      proteinPer100g: 2.5,
      carbsPer100g: 5.0,
      fatPer100g: 4.2,
      defaultServingG: 150,
      aliases: ['rau muong xao', 'rau muong'],
    ),
  ];

  static final List<LocalFoodCatalogEntry> _allEntries = () {
    final out = <LocalFoodCatalogEntry>[];
    final seen = <String>{};
    for (final item in kOfflineFoodCatalog) {
      final isBev = item.classCode == 'WHEY_SHAKE';
      out.add(
        LocalFoodCatalogEntry(
          classCode: item.classCode,
          nameVi: item.nameVi,
          kcalPer100g: item.kcalPer100g,
          proteinPer100g: item.proteinPer100g,
          carbsPer100g: item.carbsPer100g,
          fatPer100g: item.fatPer100g,
          defaultServingG: item.defaultServingG,
          isBeverage: isBev,
          category: isBev ? 'DRINK' : 'FOOD',
        ),
      );
      seen.add(item.classCode);
    }
    for (final extra in _extraEntries) {
      if (!seen.contains(extra.classCode)) {
        out.add(extra);
        seen.add(extra.classCode);
      }
    }
    return out;
  }();

  static final Map<String, LocalFoodCatalogEntry> _byCode = {
    for (final e in _allEntries) e.classCode: e,
  };

  static final RegExp _zeroSugarRe = RegExp(
    r'\bzero\b|\bno sugar\b|\bsugar free\b|\bkhong duong\b|\b0 calo\b',
  );
  static final RegExp _lessSugarRe = RegExp(
    r'\bit duong\b|\b30\s*%?\s*duong\b|\b50\s*%?\s*duong\b|\bless sugar\b',
  );
  static final RegExp _qtyUnitRe = RegExp(
    r'(\d+(?:[.,]\d+)?)\s*(muong canh|muong ca phe|tbsp|tsp|kg|ml|g|gr|gam|l|lit|qua|chen|bat|to|chai|lon|ly)\b',
  );

  static String normalize(String raw) {
    var s = raw.replaceAll('Đ', 'D').replaceAll('đ', 'd').toLowerCase();
    const map = <String, String>{
      'à': 'a', 'á': 'a', 'ả': 'a', 'ã': 'a', 'ạ': 'a',
      'ă': 'a', 'ằ': 'a', 'ắ': 'a', 'ẳ': 'a', 'ẵ': 'a', 'ặ': 'a',
      'â': 'a', 'ầ': 'a', 'ấ': 'a', 'ẩ': 'a', 'ẫ': 'a', 'ậ': 'a',
      'è': 'e', 'é': 'e', 'ẻ': 'e', 'ẽ': 'e', 'ẹ': 'e',
      'ê': 'e', 'ề': 'e', 'ế': 'e', 'ể': 'e', 'ễ': 'e', 'ệ': 'e',
      'ì': 'i', 'í': 'i', 'ỉ': 'i', 'ĩ': 'i', 'ị': 'i',
      'ò': 'o', 'ó': 'o', 'ỏ': 'o', 'õ': 'o', 'ọ': 'o',
      'ô': 'o', 'ồ': 'o', 'ố': 'o', 'ổ': 'o', 'ỗ': 'o', 'ộ': 'o',
      'ơ': 'o', 'ờ': 'o', 'ớ': 'o', 'ở': 'o', 'ỡ': 'o', 'ợ': 'o',
      'ù': 'u', 'ú': 'u', 'ủ': 'u', 'ũ': 'u', 'ụ': 'u',
      'ư': 'u', 'ừ': 'u', 'ứ': 'u', 'ử': 'u', 'ữ': 'u', 'ự': 'u',
      'ỳ': 'y', 'ý': 'y', 'ỷ': 'y', 'ỹ': 'y', 'ỵ': 'y',
    };
    final buf = StringBuffer();
    for (final ch in s.split('')) {
      buf.write(map[ch] ?? ch);
    }
    return buf
        .toString()
        .replaceAll(RegExp(r'[^a-z0-9.,/\s%]+'), ' ')
        .replaceAll(RegExp(r'\s+'), ' ')
        .trim();
  }

  static List<Map<String, dynamic>> searchLocally(String query, {int limit = 30}) {
    final q = normalize(query);
    if (q.isEmpty) {
      return _allEntries.take(limit).map((e) => e.toJson()).toList();
    }
    final scored = <(LocalFoodCatalogEntry, int)>[];
    for (final e in _allEntries) {
      final n = normalize(e.nameVi);
      var s = 0;
      if (n == q) {
        s = 100;
      } else if (e.aliases.any((a) => a == q)) {
        s = 95;
      } else if (n.startsWith(q)) {
        s = 85;
      } else if (e.aliases.any((a) => a.contains(q))) {
        s = 78;
      } else if (n.contains(q) || e.classCode.toLowerCase().contains(q)) {
        s = 68;
      }
      if (s > 0) scored.add((e, s));
    }
    scored.sort((a, b) => b.$2.compareTo(a.$2));
    return scored.take(limit).map((pair) => pair.$1.toJson()).toList();
  }

  static LocalFoodCatalogEntry? _matchSegment(String raw) {
    final norm = normalize(raw);
    if (norm.isEmpty) return null;
    // Check specific aliases (longest first)
    LocalFoodCatalogEntry? bestAlias;
    var bestLen = 0;
    for (final e in _allEntries) {
      for (final a in e.aliases) {
        if (a.length > bestLen && norm.contains(a)) {
          bestAlias = e;
          bestLen = a.length;
        }
      }
    }
    if (bestAlias != null) return bestAlias;

    for (final e in _allEntries) {
      final n = normalize(e.nameVi).split('(').first.trim();
      if (n.isNotEmpty && (norm.contains(n) || n.contains(norm))) {
        return e;
      }
    }
    if (norm.contains('uc ga')) return _byCode['GRILLED_CHICKEN_BREAST'];
    if (norm.contains('com trang')) return _byCode['WHITE_RICE'];
    if (norm.contains('trung luoc') || norm == 'trung') return _byCode['BOILED_EGG'];
    if (norm.contains('trung op la')) return _byCode['FRIED_EGG'];
    if (norm.contains('pho bo')) return _byCode['BEEF_PHO'];
    if (norm.contains('pho ga')) return _byCode['CHICKEN_PHO'];
    return null;
  }

  static double _convertUnit(double? amount, String? unit, LocalFoodCatalogEntry e) {
    if (amount == null || amount <= 0) return e.defaultServingG;
    final u = (unit ?? 'g').toLowerCase();
    if (u == 'g' || u == 'gr' || u == 'gam' || u == 'ml') {
      return amount.clamp(1.0, 5000.0);
    }
    if (u == 'kg' || u == 'l' || u == 'lit') {
      return (amount * 1000.0).clamp(1.0, 5000.0);
    }
    if (u == 'qua') {
      if (e.classCode == 'BOILED_EGG' || e.classCode == 'FRIED_EGG') {
        return amount * 50.0;
      }
      if (e.classCode == 'BANANA') return amount * 120.0;
      return amount * e.defaultServingG;
    }
    if (u == 'chen' || u == 'bat') return amount * 150.0;
    if (u == 'to') return amount * 450.0;
    if (u == 'muong canh' || u == 'tbsp') {
      if (e.classCode == 'ING_COOKING_OIL') return amount * 14.0;
      if (e.classCode == 'ING_SUGAR') return amount * 12.0;
      if (e.classCode == 'ING_CONDENSED_MILK') return amount * 20.0;
      return amount * 15.0;
    }
    if (u == 'muong ca phe' || u == 'tsp') return amount * 5.0;
    if (u == 'lon' && (e.classCode == 'DRINK_COLA' || e.classCode == 'DRINK_CITRUS_SODA')) {
      return amount * 330.0;
    }
    return amount * e.defaultServingG;
  }

  static Map<String, dynamic> estimateLocally({
    String dishName = '',
    String ingredientsText = '',
    List<Map<String, dynamic>> ingredients = const [],
  }) {
    final items = <Map<String, dynamic>>[];
    final unmatched = <String>[];

    void addComputed(
      LocalFoodCatalogEntry entry,
      double grams, {
      required bool zeroSugar,
      required bool lessSugar,
    }) {
      var kcal100 = entry.kcalPer100g;
      var carbs100 = entry.carbsPer100g;
      var prot100 = entry.proteinPer100g;
      var fat100 = entry.fatPer100g;
      var nameVi = entry.nameVi;

      if (zeroSugar && entry.isBeverage && kcal100 > 0) {
        if (entry.classCode == 'ING_MILK_TEA' ||
            entry.classCode == 'ING_MILK_COFFEE' ||
            entry.classCode == 'ING_FRESH_MILK_SWEET') {
          kcal100 *= 0.65;
          carbs100 *= 0.65;
        } else {
          kcal100 = 0;
          carbs100 = 0;
          prot100 = 0;
          fat100 = 0;
        }
        nameVi = '$nameVi (Không đường)';
      } else if (lessSugar && entry.isBeverage && kcal100 > 0) {
        kcal100 *= 0.75;
        carbs100 *= 0.75;
        nameVi = '$nameVi (Ít đường)';
      }

      final f = grams / 100.0;
      final cal = ((kcal100 * f) * 10).round() / 10.0;
      final cMin = cal <= 0 ? 0 : ((cal * 0.85) / 5).floor() * 5;
      final cMax = cal <= 0 ? 0 : (((cal * 1.15) / 5).ceil() * 5).clamp(cMin + 5, 9999);
      items.add({
        'class_code': entry.classCode,
        'name_vi': nameVi,
        'confidence': 1.0,
        'bbox_norm': [0.0, 0.0, 1.0, 1.0],
        'estimated_grams': ((grams) * 10).round() / 10.0,
        'calories': cal,
        'calories_min': cMin,
        'calories_max': cMax,
        'calories_range_label': cal <= 0 ? '0 kcal' : '~$cMin – $cMax kcal',
        'protein_g': ((prot100 * f) * 10).round() / 10.0,
        'carbs_g': ((carbs100 * f) * 10).round() / 10.0,
        'fat_g': ((fat100 * f) * 10).round() / 10.0,
      });
    }

    final hasStructured = ingredients.isNotEmpty;
    final hasText = ingredientsText.trim().isNotEmpty;
    if (hasStructured || hasText) {
      for (final raw in ingredients) {
        final code = (raw['class_code'] ?? '').toString().toUpperCase();
        final name = (raw['name'] ?? '').toString();
        final amt = (raw['amount'] as num?)?.toDouble();
        final unit = (raw['unit'] ?? 'g').toString();
        final entry = _byCode[code] ?? _matchSegment(name);
        if (entry == null) {
          if (name.trim().isNotEmpty) unmatched.add(name.trim());
          continue;
        }
        final norm = normalize(name);
        addComputed(
          entry,
          _convertUnit(amt, unit, entry),
          zeroSugar: _zeroSugarRe.hasMatch(norm),
          lessSugar: _lessSugarRe.hasMatch(norm),
        );
      }
      if (hasText) {
        for (final seg in ingredientsText.split(RegExp(r'[,;\n+]+'))) {
          final trimmed = seg.trim();
          if (trimmed.isEmpty) continue;
          final norm = normalize(trimmed);
          final matches = _qtyUnitRe.allMatches(norm).toList();
          RegExpMatch? chosen;
          for (final m in matches) {
            final u = m.group(2) ?? '';
            if (u == 'g' || u == 'gr' || u == 'gam' || u == 'kg' || u == 'ml' || u == 'l' || u == 'lit') {
              chosen = m;
              break;
            }
          }
          chosen ??= matches.isNotEmpty ? matches.first : null;
          final amt = chosen != null
              ? double.tryParse(chosen.group(1)!.replaceAll(',', '.'))
              : null;
          final unit = chosen?.group(2);
          final entry = _matchSegment(trimmed);
          if (entry == null) {
            unmatched.add(trimmed);
            continue;
          }
          addComputed(
            entry,
            _convertUnit(amt, unit, entry),
            zeroSugar: _zeroSugarRe.hasMatch(norm),
            lessSugar: _lessSugarRe.hasMatch(norm),
          );
        }
      }
    } else if (dishName.trim().isNotEmpty) {
      for (final seg in dishName.split(RegExp(r'[,;\n+]+'))) {
        final trimmed = seg.trim();
        if (trimmed.isEmpty) continue;
        final norm = normalize(trimmed);
        final matches = _qtyUnitRe.allMatches(norm).toList();
        RegExpMatch? chosen;
        for (final m in matches) {
          final u = m.group(2) ?? '';
          if (u == 'g' || u == 'gr' || u == 'gam' || u == 'kg' || u == 'ml' || u == 'l' || u == 'lit') {
            chosen = m;
            break;
          }
        }
        chosen ??= matches.isNotEmpty ? matches.first : null;
        final amt = chosen != null
            ? double.tryParse(chosen.group(1)!.replaceAll(',', '.'))
            : null;
        final unit = chosen?.group(2);
        final entry = _matchSegment(trimmed);
        if (entry == null) {
          unmatched.add(trimmed);
          continue;
        }
        addComputed(
          entry,
          _convertUnit(amt, unit, entry),
          zeroSugar: _zeroSugarRe.hasMatch(norm),
          lessSugar: _lessSugarRe.hasMatch(norm),
        );
      }
    }

    final totalCal = items.fold<double>(0, (s, e) => s + (e['calories'] as num).toDouble());
    final totalMin = items.fold<int>(0, (s, e) => s + (e['calories_min'] as num).toInt());
    final totalMax = items.fold<int>(0, (s, e) => s + (e['calories_max'] as num).toInt());
    final disclaimer = items.isEmpty
        ? 'Chưa khớp được món ăn hay nguyên liệu nào. Hãy thử nhập rõ tên món hơn hoặc chọn từ danh sách.'
        : (unmatched.isNotEmpty
            ? 'Chưa tìm thấy: ${unmatched.join(', ')}. Giá trị dinh dưỡng mang tính tham khảo (dữ liệu offline).'
            : 'Giá trị dinh dưỡng được ước tính tham khảo từ bảng dữ liệu offline.');

    return {
      'inference_time_ms': 2,
      'model_version': 'vn-nutrition-local-v1.0',
      'detected_items': items,
      'total_nutrition': {
        'calories': ((totalCal) * 10).round() / 10.0,
        'calories_min': totalMin,
        'calories_max': totalMax,
        'calories_range_label': totalCal <= 0 ? '0 kcal' : '~$totalMin – $totalMax kcal',
        'protein_g': ((items.fold<double>(0, (s, e) => s + (e['protein_g'] as num).toDouble())) * 10).round() / 10.0,
        'carbs_g': ((items.fold<double>(0, (s, e) => s + (e['carbs_g'] as num).toDouble())) * 10).round() / 10.0,
        'fat_g': ((items.fold<double>(0, (s, e) => s + (e['fat_g'] as num).toDouble())) * 10).round() / 10.0,
      },
      'disclaimer': disclaimer,
      'unmatched_items': unmatched,
    };
  }
}
