import '../../../core/database/workout_tables.drift.dart';

/// Chi tiết một lỗi sai điển hình của bài tập.
class ExerciseBadFormDetail {
  const ExerciseBadFormDetail({
    required this.error,
    required this.risk,
    required this.fix,
  });

  final String error;
  final String risk;
  final String fix;
}

/// Bộ hướng dẫn kỹ thuật 4 phần bằng Tiếng Việt tự nhiên cho từng bài tập 3D.
class ExerciseCoachingGuide {
  const ExerciseCoachingGuide({
    required this.setupSteps,
    required this.eccentricDetail,
    required this.isometricDetail,
    required this.concentricDetail,
    required this.mindMuscleCue,
    required this.badFormDetails,
  });

  final List<String> setupSteps;
  final String eccentricDetail;
  final String isometricDetail;
  final String concentricDetail;
  final String mindMuscleCue;
  final List<ExerciseBadFormDetail> badFormDetails;

  /// Lấy bộ hướng dẫn theo [ExerciseModel.code], fallback an toàn cho mọi bài tập mới.
  static ExerciseCoachingGuide forExercise(ExerciseModel exercise) {
    final curated = _guidesByCode[exercise.code.trim().toUpperCase()];
    if (curated != null) {
      return curated;
    }
    return _buildFallbackGuide(exercise);
  }

  /// Kiểm tra bài tập có bộ hướng dẫn biên soạn riêng hay không.
  static bool hasCuratedGuide(String code) =>
      _guidesByCode.containsKey(code.trim().toUpperCase());

  static ExerciseCoachingGuide _buildFallbackGuide(ExerciseModel exercise) {
    final setups = exercise.setupGuide.values
        .map((v) => v.toString().trim())
        .where((v) => v.isNotEmpty)
        .toList();
    final warnings = exercise.badFormWarnings
        .map(
          (w) => ExerciseBadFormDetail(
            error: w,
            risk: 'Làm giảm hiệu quả tác động vào nhóm cơ mục tiêu và tăng nguy cơ quá tải khớp.',
            fix: 'Hạ bớt mức tạ, khóa chặt cơ lõi và thực hiện chậm đúng nhịp ở chế độ Chuẩn kỹ thuật.',
          ),
        )
        .toList();
    return ExerciseCoachingGuide(
      setupSteps: setups.isNotEmpty
          ? setups
          : ['Ổn định tư thế bàn chân và khóa chắc xương bả vai trước khi phát lực.'],
      eccentricDetail: '2–3 giây · Hít sâu vào bụng, hạ tạ có kiểm soát theo đúng quỹ đạo khớp.',
      isometricDetail: '0.5–1 giây · Giữ chắc tư thế tại điểm chuyển hướng, tuyệt đối không bật nảy lấy đà.',
      concentricDetail: '1–1.5 giây · Thở ra dứt khoát, phát lực đều đẩy/kéo bằng nhóm cơ mục tiêu.',
      mindMuscleCue: 'Tập trung cảm nhận nhóm cơ chính co giãn qua từng milimét chuyển động.',
      badFormDetails: warnings.isNotEmpty
          ? warnings
          : const [
              ExerciseBadFormDetail(
                error: 'Mất kiểm soát tốc độ và dùng đà thân người để hoàn thành nhịp tập.',
                risk: 'Gây áp lực dư thừa lên cột sống thắt lưng và khớp.',
                fix: 'Giữ nhịp hạ 2–3 giây và chuyển sang tab Lỗi sai trên mô hình 3D để đối chiếu.',
              ),
            ],
    );
  }

  static const Map<String, ExerciseCoachingGuide> _guidesByCode = {
    'BARBELL_BENCH_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa trên ghế phẳng, mắt nằm ngay dưới thanh đòn tạ.',
        'Khép nhẹ và nhấn hai bả vai xuống mặt ghế (Shoulder Packing), ưỡn ngực tự nhiên.',
        'Đặt hai bàn chân đạp chắc xuống sàn, nắm thanh đòn rộng ~1.5 lần độ rộng vai.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu gồng bụng, hạ thanh đòn có kiểm soát về ngang giữa ngực (khép khuỷu ~45°).',
      isometricDetail: '0.5 giây · Dừng nhẹ khi thanh đòn chạm nhẹ ngực, giữ ngực cao không nảy tạ.',
      concentricDetail: '1–1.5 giây · Đạp gót chân xuống sàn, thở ra và đẩy tạ hướng hơi chéo về phía trên mắt.',
      mindMuscleCue: 'Tưởng tượng hai bắp tay đang ép thanh đòn vào giữa ngực (căng đều Mat_Muscle_Chest).',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xòe khuỷu tay 90° ngang vai và nhấc hông khỏi ghế.',
          risk: 'Tăng áp lực chèn ép dây chằng khớp vai trước (Rotator Cuff) và lưng dưới.',
          fix: 'Khép nhẹ khuỷu tay về góc ~45° so với thân, giữ mông dán chặt mặt ghế.',
        ),
      ],
    ),
    'INCLINE_DUMBBELL_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Chỉnh ghế dốc lên 30° (không quá dốc để tránh vai trước gánh thay ngực trên).',
        'Đạp chân vững, nhấn lưng trên & vai sát đệm ghế, giữ hai quả tạ đơn ngay trên vai.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ tạ sang hai bên ngực trên với cổ tay thẳng và khuỷu mở ~45–60°.',
      isometricDetail: '0.5–1 giây · Giữ tạ ngang tầm ngực trên để cảm nhận cơ ngực trên kéo giãn hết biên độ.',
      concentricDetail: '1–1.5 giây · Thở ra, đẩy hai quả tạ theo hình vòng cung hội tụ phía trên ngực trên.',
      mindMuscleCue: 'Tập trung đẩy bằng phần ngực sát xương đòn và siết nhẹ khi hai quả tạ gần chạm nhau.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Chỉnh ghế quá dốc (>45°) hoặc để hai quả tạ va mạnh vào nhau ở đỉnh.',
          risk: 'Biến bài ngực trên thành đẩy vai trước và mất lực căng liên tục ở cơ ngực.',
          fix: 'Khóa góc ghế 30°, giữ khoảng cách hở ~5 cm ở đỉnh thay vì chạm cụng tạ.',
        ),
      ],
    ),
    'PUSH_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Chống hai lòng bàn tay rộng hơn vai một chút, mũi chân chống vững tạo thân thẳng từ gót tới đầu.',
        'Siết chặt cơ bụng và cơ mông để hông không bị võng xuống.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ ngực xuống gần chạm sàn (~2–3 cm), khuỷu tay hướng chéo 45° về sau.',
      isometricDetail: '0.5 giây · Giữ ngực sát mặt sàn mà không buông lỏng thân người xuống đất.',
      concentricDetail: '1–1.5 giây · Thở ra mạnh, đẩy lòng bàn tay xuống sàn để nâng thân người thành một khối thống nhất.',
      mindMuscleCue: 'Cảm giác như đẩy mặt sàn ra xa kết hợp ép hai cánh tay vào nhau để kích hoạt cơ ngực.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Võng thắt lưng hoặc đẩy mông nhô cao như chữ V.',
          risk: 'Chèn ép đốt sống thắt lưng L4–L5 và giảm tải vào cơ ngực/cơ lõi.',
          fix: 'Hơi cuộn xương chậu vào trong, siết bụng & mông suốt 100% chuyển động.',
        ),
      ],
    ),
    'CABLE_CHEST_FLY': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng bước một chân lên trước giữa hai trụ cáp, nắm hai tay cầm với khuỷu tay hơi cong ~15°.',
        'Ưỡn ngực, hạ vai xuống và nghiêng nhẹ thân người 10° về trước.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, mở rộng hai cánh tay sang ngang theo hình cánh cung vừa tầm vai.',
      isometricDetail: '0.5 giây · Dừng nhẹ khi cảm thấy dải cơ ngực căng giãn tối đa trước khi khớp vai kéo ra sau quá mức.',
      concentricDetail: '1–1.5 giây · Thở ra, khép hai cánh tay lại như đang ôm một thân cây lớn trước ngực.',
      mindMuscleCue: 'Giữ góc khuỷu tay cố định từ đầu tới cuối — chuyển động chỉ diễn ra ở khớp vai để cô lập cơ ngực.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gập khuỷu tay quá sâu biến động tác ép ngực thành đẩy tạ.',
          risk: 'Cơ vai trước và tay trước gánh phần lớn tải trọng thay cho cơ ngực.',
          fix: 'Giảm mức tạ cáp, giữ khuỷu tay chỉ hơi cong tự nhiên ~15° suốt rep.',
        ),
      ],
    ),
    'MACHINE_CHEST_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Điều chỉnh chiều cao ghế sao cho hai tay cầm nằm ngang mức giữa ngực.',
        'Khép nhẹ và nhấn chặt hai bả vai áp sát đệm lưng ghế (Scapular Retraction), chân đạp vững trên sàn.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu gồng lõi, mở rộng khuỷu tay kiểm soát đưa tay cầm lùi về ngang giữa ngực (góc khuỷu ~50–60°).',
      isometricDetail: '0.5 giây · Giữ căng hai dải cơ ngực tại điểm thu về sâu nhất trước khi phát lực.',
      concentricDetail: '1–1.5 giây · Thở ra dứt khoát, đẩy tay cầm về trước gần thẳng cánh tay mà không nhô vai rời đệm ghế.',
      mindMuscleCue: 'Giữ lồng ngực mở cao hơn vai — cảm giác dùng lực ép hai nách tiến về phía nhau.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhô vai và cuộn lưng trên rời khỏi đệm tựa khi đẩy tạ hết tầm.',
          risk: 'Mất khóa xương bả vai khiến cơ vai trước gánh lực thay cho cơ ngực.',
          fix: 'Ghì hai xương bả vai cố định vào mặt đệm suốt cả pha đẩy lẫn pha thu tay.',
        ),
      ],
    ),
    'BARBELL_DEADLIFT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng giữa thanh đòn sao cho thanh nằm ngay trên giữa mu bàn chân (~2–3 cm trước ống đồng).',
        'Đẩy hông ra sau, gập người nắm tạ sát ngoài cẳng chân, khóa bả vai xuống (ép xô), ưỡn ngực.',
      ],
      eccentricDetail: '2 giây · Hít sâu gồng bụng, đẩy hông ra sau trước để thanh đòn đi sát đùi qua gối rồi hạ xuống sàn.',
      isometricDetail: '0.5–1 giây · Đặt tạ ổn định chạm sàn hoàn toàn (Dead Stop), hít lại hơi mới giữ lưng thẳng.',
      concentricDetail: '1–1.5 giây · Đạp mạnh chân xuống sàn đẩy hông tiến thẳng về thanh đòn tới khi đứng thẳng hoàn toàn.',
      mindMuscleCue: 'Kéo độ rơ thanh tạ ("lách tách") trước khi nhấc và giữ đòn tạ bám sát đường thẳng dọc ống chân.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Cong gù lưng dưới (Cat-Back) khi nhấc tạ hoặc ngả người quá mức khi khóa đỉnh.',
          risk: 'Lực cắt cực lớn lên đĩa đệm L4–L5/L5–S1 gây thoát vị hoặc đau lưng cấp.',
          fix: 'Nâng ngực, kéo xô hướng túi quần sau và giữ gót chân đạp chắc xuống sàn.',
        ),
      ],
    ),
    'BARBELL_BENT_OVER_ROW': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng chân rộng bằng hông, đẩy hông ra sau gập thân trên ~40–45° giữ lưng hoàn toàn phẳng.',
        'Nắm thanh đòn rộng hơn vai một chút, tạ treo tự nhiên ngay dưới vai.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ đòn tạ xuống có kiểm soát mà không làm gù lưng trên.',
      isometricDetail: '0.5–1 giây · Tạm dừng nhẹ khi hai tay duỗi hết kiểm soát, vẫn giữ gồng bụng.',
      concentricDetail: '1–1.5 giây · Thở ra, kéo khuỷu tay hướng lên trần để thanh đòn chạm nhẹ vùng rốn/bụng dưới.',
      mindMuscleCue: 'Tưởng tượng kéo hai khuỷu tay sát mạn sườn và ép hai bả vai chạm vào nhau ở đỉnh.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Cong lưng dưới hoặc nhún hông bật người lên để giật tạ.',
          risk: 'Chấn thương đĩa đệm thắt lưng khi chịu mô-men gập lớn.',
          fix: 'Hít sâu gồng bụng cứng (Valsalva nhẹ), hạ mức tạ xuống đủ để giữ lưng bất động.',
        ),
      ],
    ),
    'LAT_PULLDOWN': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi khóa đùi chắc dưới đệm giữ gối, nắm thanh đòn rộng hơn vai.',
        'Ưỡn nhẹ ngực, ngả thân người ra sau ~10–15° cố định.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, trả thanh kéo lên cao từ từ để dải cơ xô mở rộng hết tầm.',
      isometricDetail: '0.5 giây · Giữ hai cánh tay giãn căng trên đỉnh 0.5s trước khi bắt đầu nhịp kéo mới.',
      concentricDetail: '1–1.5 giây · Thở ra, ghì hai bả vai xuống và kéo thanh đòn về trước ngực trên.',
      mindMuscleCue: 'Nắm hờ bằng 4 ngón + ngón cái đặt cùng phía để giảm mỏi cẳng tay, dẫn lực hoàn toàn bằng cơ xô.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ngả hẳn lưng ra sau quá 35° để dùng cân nặng cơ thể giật tạ.',
          risk: 'Chuyển tải sang lưng giữa/cầu vai và gây giật cột sống thắt lưng.',
          fix: 'Giữ thân người cố định ~10–15°, chỉ di chuyển cánh tay kéo thẳng xuống.',
        ),
      ],
    ),
    'SEATED_CABLE_ROW': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi thẳng lưng, hai chân đặt vững lên bàn đạp với đầu gối hơi chùng ~15°.',
        'Nắm tay chữ V, kéo nhẹ bả vai ra sau hạ thấp cổ, giữ ngực mở.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, thả tay cầm về trước có kiểm soát để hai bả vai mở rộng.',
      isometricDetail: '0.5 giây · Giữ thẳng cột sống thắt lưng khi cơ lưng được kéo giãn hết cỡ.',
      concentricDetail: '1–1.5 giây · Thở ra, kéo tay chữ V sát vùng bụng dưới và giữ ép lưng giữa 1 giây.',
      mindMuscleCue: 'Giữ thân người thẳng như tượng đài — không lắc lư trước sau theo khối tạ.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đu người ra trước và ngả quá sâu ra sau khi kéo cáp.',
          risk: 'Dùng động lượng lưng dưới thay vì lực co rút của lưng giữa và xô.',
          fix: 'Cố định góc thân 90–95°, kéo khuỷu tay đi sát thân về phía hông.',
        ),
      ],
    ),
    'ONE_ARM_DUMBBELL_ROW': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt một đầu gối và cùng bên tay chống thẳng vững chắc trên ghế phẳng, chân còn lại bước rộng trụ chặt trên sàn.',
        'Giữ lưng hoàn toàn phẳng gần song song mặt sàn (~15°), tay còn lại cầm tạ đơn duỗi thẳng tự nhiên dưới vai.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ quả tạ xuống thẳng đứng có kiểm soát để mở nhẹ xương bả vai kéo giãn hết phần cơ xô.',
      isometricDetail: '0.5 giây · Cảm nhận dải cơ lưng xô kéo dài hết biên độ mà không xoay vai chúi xuống.',
      concentricDetail: '1 giây · Thở ra, dẫn khuỷu tay kéo theo đường vòng cung về phía túi quần sau/hông chứ không kéo thẳng lên vai.',
      mindMuscleCue: 'Hãy nghĩ cánh tay chỉ là cái móc treo tạ — lực kéo bắt nguồn từ xương bả vai và cơ lưng xô bên dưới.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xoay vặn cột sống ngửa vai lên trần và giật thân người lấy đà.',
          risk: 'Gây lực xoắn bất đối xứng lên cột sống thắt lưng và làm cầu vai cướp tải.',
          fix: 'Khóa hai hông và hai vai ngang bằng song song mặt đất từ lúc bắt đầu đến khi kết thúc hiệp.',
        ),
      ],
    ),
    'BARBELL_OVERHEAD_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng hai chân rộng bằng vai, nắm thanh đòn rộng hơn vai nhẹ với cẳng tay thẳng đứng dưới cổ tay.',
        'Siết chặt cơ mông và cơ bụng để khóa khung chậu trước khi đẩy thanh đòn rời ngực trên.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu giữ hơi lõi, thu nhẹ cằm ra sau để hạ thanh đòn thẳng đứng về ngang xương đòn.',
      isometricDetail: '0.5 giây · Giữ khuỷu tay hướng hơi chếch ~35° về trước ngay dưới thanh tạ ở điểm đáy.',
      concentricDetail: '1–1.5 giây · Thở ra khi thanh tạ vừa vượt qua đỉnh trán, đẩy thẳng qua đỉnh đầu và hơi đưa đầu về trước.',
      mindMuscleCue: 'Đường đi thanh đòn phải thẳng đứng — tưởng tượng đẩy qua trần nhà bằng toàn bộ vai trước và vai giữa.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ngả lưng dưới cong vồng quá mức (Hyperextension) để biến bài đẩy vai thành đẩy ngực.',
          risk: 'Dồn nén áp lực cắt lên đốt sống thắt lưng khi chịu tải đứng.',
          fix: 'Siết cứng cơ mông + gồng chặt cơ bụng ấn xương sườn xuống trong suốt quá trình đẩy.',
        ),
      ],
    ),
    'DUMBBELL_LATERAL_RAISE': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng chân rộng bằng vai, hơi nghiêng thân trên 5–10°, cầm hai tạ đơn bên hông với khuỷu hơi cong.',
        'Hạ bả vai xuống để cô lập cầu vai trên.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ tạ xuống từ từ bên đùi, luôn giữ căng nhẹ cơ vai giữa.',
      isometricDetail: '0.5 giây · Không đặt tạ nghỉ sát đùi — dừng cách thân ~5 cm để giữ áp lực liên tục.',
      concentricDetail: '1 giây · Thở ra, vung nhẹ khuỷu tay sang hai bên chếch 15° về trước lên ngang tầm vai.',
      mindMuscleCue: 'Tưởng tượng đẩy hai quả tạ sang hai bức tường xa thay vì nhấc lên trời, giữ mu bàn tay song song sàn.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhún vai lên mang tai và vung lưng lấy đà quá mức.',
          risk: 'Cơ cầu vai trên (Traps) cướp hết tải và dễ gây kẹt gân vai.',
          fix: 'Chọn tạ vừa sức, giữ vai thấp và đưa tay lên tối đa ngang vai (~85–90°).',
        ),
      ],
    ),
    'CABLE_FACE_PULL': ExerciseCoachingGuide(
      setupSteps: [
        'Chỉnh ròng rọc ngang tầm mặt/ngực trên, nắm hai nhánh dây thừng với ngón cái hướng về phía mình.',
        'Bước lùi 2 bước cho dây căng, chân đặt trước–sau giữ thăng bằng.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, duỗi hai tay về phía trước mặt có kiểm soát để mở hai bả vai.',
      isometricDetail: '0.5–1 giây · Tạm dừng nhẹ khi dây căng trước mặt mà vẫn giữ thân đứng vững.',
      concentricDetail: '1–1.5 giây · Thở ra, kéo dây về hai bên tai (trán) đồng thời xoay cẳng tay hướng nắm đấm ra sau.',
      mindMuscleCue: 'Kéo sao cho bàn tay ngang hàng hoặc cao hơn khuỷu tay ở cuối pha kéo (tạo dáng chữ W).',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hạ khuỷu tay thấp hơn cổ tay hoặc kéo dây đâm thẳng vào trán.',
          risk: 'Mất tác dụng xoay ngoài bảo vệ vai và giảm kích thích cơ vai sau.',
          fix: 'Tách rộng hai nhánh dây sang hai bên đầu như động tác gồng bắp tay thể hình.',
        ),
      ],
    ),
    'DUMBBELL_SHOULDER_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi tựa lưng trên ghế dốc ~80° giữ lưng áp sát đệm.',
        'Đưa hai quả tạ đơn ngang tai với khuỷu tay hơi hướng về trước (~20–30° trong mặt phẳng xương bả vai).',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ tạ xuống từ từ ngang tầm dái tai mà không bẻ gập cổ tay.',
      isometricDetail: '0.5 giây · Giữ khuỷu tay ngay dưới cổ tay để bảo toàn đòn bẩy lực an toàn.',
      concentricDetail: '1–1.5 giây · Thở ra, đẩy thẳng hai quả tạ lên gần chạm nhẹ phía trên đỉnh đầu.',
      mindMuscleCue: 'Không xòe hai khuỷu tay sang ngang 180° — đưa nhẹ về trước giúp khớp vai hoạt động êm mượt.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ưỡn cong lưng dưới rời khỏi đệm ghế khi đẩy tạ nặng.',
          risk: 'Dồn áp lực lên cột sống thắt lưng và biến động tác thành đẩy ngực trên.',
          fix: 'Siết chặt cơ bụng ấn lưng sát mặt ghế, giảm tạ nếu không giữ được lưng thẳng.',
        ),
      ],
    ),
    'BARBELL_BICEP_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng chân rộng bằng vai, nắm thanh đòn thẳng hoặc EZ rộng bằng vai, lòng bàn tay ngửa.',
        'Ép hai khuỷu tay sát hai bên mạn sườn, gồng chặt mông & bụng để khóa thân người.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ tạ xuống chậm rãi tới khi tay duỗi gần thẳng mà không thả rơi tự do.',
      isometricDetail: '0.5 giây · Giữ khuỷu tay yên tại chỗ bên sườn ở điểm thấp nhất.',
      concentricDetail: '1–1.5 giây · Thở ra, cuốn cẳng tay lên uốn tạ về gần ngực trên và siết mạnh tay trước.',
      mindMuscleCue: 'Khuỷu tay đóng vai trò như bản lề cố định — chỉ phần cẳng tay chuyển động.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Vung lưng ra sau và đẩy khuỷu tay trôi ra trước quá xa.',
          risk: 'Cơ vai trước và lưng dưới gánh thay cơ tay trước (Biceps).',
          fix: 'Giữ bả vai khép sau, không để cổ tay gập gãy về phía trong.',
        ),
      ],
    ),
    'DUMBBELL_HAMMER_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng vững vàng, mỗi tay cầm một quả tạ đơn đặt dọc thân với lòng bàn tay hướng vào đùi (Neutral Grip).',
        'Giữ cổ tay thẳng và khuỷu tay ép sát thân.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ tạ dọc thân có kiểm soát, không xoay lật cổ tay.',
      isometricDetail: '0.5 giây · Giữ tay căng nhẹ ở đáy rep trước khi cuốn lên.',
      concentricDetail: '1–1.5 giây · Thở ra, cuốn tạ thẳng lên hướng về phía vai đồng thời siết chặt cơ cánh tay quay & tay trước.',
      mindMuscleCue: 'Giữ ngón cái luôn hướng thẳng lên trần như động tác cầm búa gõ.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đu đưa thân người hoặc cuốn tạ vắt chéo qua trước ngực lấy đà.',
          risk: 'Giảm thời gian chịu tải của cơ Brachialis và cẳng tay.',
          fix: 'Cuốn từng tay hoặc luân phiên chậm rãi, giữ vai đứng yên hoàn toàn.',
        ),
      ],
    ),
    'CABLE_BICEP_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng đối diện trụ ròng rọc thấp, chân rộng bằng vai, hai tay nắm ngửa thanh thẳng với độ rộng ngang vai.',
        'Ép cố định hai khuỷu tay sát mạn sườn và lùi nửa bước để dây cáp luôn có lực căng ngay từ điểm đáy.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ thanh cáp xuống có kiểm soát gần thẳng tay mà vẫn giữ căng bắp tay trước.',
      isometricDetail: '0.5 giây · Giữ khuỷu tay yên cạnh hông ở đáy chuyển động, không để vai trôi chúi về trước.',
      concentricDetail: '1 giây · Thở ra, cuốn cẳng tay lên hướng về vai trước đồng thời siết chặt cơ nhị đầu ở đỉnh 0.5 giây.',
      mindMuscleCue: 'Khác với tạ đơn, lực cáp căng đều suốt 100% quỹ đạo — tập trung ép chặt bắp tay ở cả nửa dưới lẫn đỉnh.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhấc bổng vai lên cao theo nhịp kéo hoặc ngả người ra sau giật thanh cáp.',
          risk: 'Cơ cầu vai trên và lưng dưới gánh tải thay cho cơ bắp tay trước.',
          fix: 'Giữ hai vai hạ thấp tự nhiên rời xa tai và chỉ chuyển động quanh bản lề khuỷu tay.',
        ),
      ],
    ),
    'CABLE_TRICEP_PUSHDOWN': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng trước trụ cáp cao, hơi cúi thân nhẹ 10°, ép chặt hai khuỷu tay cố định vào mạn sườn.',
        'Nắm hai đầu dây thừng ngang tầm ngực.',
      ],
      eccentricDetail: '2 giây · Hít sâu, cho cẳng tay đi lên cao tối đa ngang tầm ngực sao cho khuỷu tay không nhấc lên theo.',
      isometricDetail: '0.5 giây · Giữ dây ở vị trí co khuỷu cao nhất mà lưng và vai vẫn bất động.',
      concentricDetail: '1 giây · Thở ra, ấn thẳng cẳng tay xuống và hơi tách nhẹ hai nhánh dây về hai bên đùi.',
      mindMuscleCue: 'Tưởng tượng chỉ duỗi thẳng khớp khuỷu tay và bóp chặt cơ tam đầu ở điểm đáy 0.5s.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhấc khuỷu tay trôi ra trước khi hạ lên hoặc đổ cả trọng lượng thân đè dây.',
          risk: 'Cơ lưng xô và ngực gánh lực đẩy xuống thay cho cơ tay sau.',
          fix: 'Khóa cứng bắp tay trên ép vào sườn, chỉ gập và duỗi khớp khuỷu.',
        ),
      ],
    ),
    'OVERHEAD_DUMBBELL_TRICEP_EXT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng hoặc ngồi thẳng lưng, hai tay đan ôm mặt trong đĩa tạ đơn đưa thẳng lên qua đỉnh đầu.',
        'Khép hai khuỷu tay hướng chếch về trước, giữ gồng cơ lõi để không võng lưng.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, gập khuỷu tay đưa tạ ra phía sau gáy tới khi cơ tay sau giãn tối đa.',
      isometricDetail: '0.5 giây · Dừng nhẹ sau gáy, tránh để tạ đập vào cổ hoặc gáy.',
      concentricDetail: '1–1.5 giây · Thở ra, duỗi cẳng tay đẩy quả tạ thẳng lên đỉnh đầu.',
      mindMuscleCue: 'Bài tập vàng cho đầu dài cơ tay sau — giữ khuỷu tay càng khép gần đầu càng hiệu quả.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xòe rộng hai khuỷu tay sang hai bên tai và ưỡn võng lưng dưới.',
          risk: 'Căng khớp vai và giảm kích thích đầu dài cơ tam đầu.',
          fix: 'Siết cơ bụng, hướng hai khuỷu tay thẳng lên phía trên hơi chếch trước.',
        ),
      ],
    ),
    'CLOSE_GRIP_BENCH_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa trên ghế phẳng, hai bả vai ép chặt xuống đệm, bàn chân đạp vững trên sàn.',
        'Nắm thanh đòn rộng xấp xỉ ngang vai (~2 bên sườn), cổ tay giữ thẳng vuông góc sàn.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, khép hai khuỷu tay đi sát thân (~20°) hạ thanh tạ về vùng chấn thủy/ngực dưới.',
      isometricDetail: '0.5 giây · Dừng nhẹ khi thanh đòn chạm nhẹ ngực dưới, kiểm tra cẳng tay vẫn thẳng đứng.',
      concentricDetail: '1–1.5 giây · Thở ra, phát lực chủ yếu bằng cơ tay sau và ngực trong đẩy tạ thẳng lên vị trí khóa.',
      mindMuscleCue: 'Cảm nhận phần mặt sau cánh tay gánh tải chủ đạo khi khuỷu tay đi sát hai bên thân người.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nắm hai tay sát dính vào nhau ở giữa đòn tạ gây xoắn cổ tay và xòe rộng khuỷu tay.',
          risk: 'Gây chấn thương khớp cổ tay (Ulnar Deviation) và đau khuỷu tay.',
          fix: 'Chỉ cần nắm hẹp bằng độ rộng vai — đủ để kích hoạt tối đa cơ tam đầu mà cổ tay vẫn thoải mái.',
        ),
      ],
    ),
    'BARBELL_SQUAT': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt thanh đòn lên phần cầu vai/vai sau (High-Bar/Low-Bar), chân rộng hơn vai một chút, mũi chân mở 15–30°.',
        'Hít một hơi thật sâu vào bụng gồng cứng cơ lõi (Bracing) trước khi hạ hông.',
      ],
      eccentricDetail: '2–3 giây · Đẩy nhẹ hông ra sau kết hợp gập gối tiến theo hướng mũi chân, hạ người xuống tới khi đùi song song sàn.',
      isometricDetail: '0.5 giây · Dừng nhẹ tại đáy Squat mà không thả lỏng bụng hay nảy gối.',
      concentricDetail: '1–1.5 giây · Đạp cả bàn chân xuống sàn đẩy hông & ngực lên cùng tốc độ, thở ra qua điểm nặng.',
      mindMuscleCue: 'Giữ 3 điểm chạm sàn vững (gót + ụ ngón cái + ụ ngón út) và mở gối theo đúng hướng mũi chân.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gối chụm vào trong (Knee Valgus), nhón gót hoặc gập cong lưng dưới (Butt Wink).',
          risk: 'Chấn thương dây chằng gối ACL/sụn chêm và chèn ép đĩa đệm thắt lưng.',
          fix: 'Chủ động đẩy hai đầu gối mở nhẹ ra ngoài theo mũi chân và giữ lưng phẳng suốt đường đi.',
        ),
      ],
    ),
    'GOBLET_SQUAT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng chân rộng hơn vai nhẹ, mũi chân mở 15–20°, hai bàn tay nâng đỡ sát một đầu quả tạ đơn trước xương ức.',
        'Hạ bả vai xuống, khép nhẹ hai khuỷu tay hướng xuống dưới và gồng chặt cơ lõi.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, đẩy hông ra sau và hạ người xuống sâu sao cho hai khuỷu tay lọt gọn vào mặt trong hai gối.',
      isometricDetail: '0.5–1 giây · Giữ đáy Squat với lồng ngực mở thẳng cao, tránh gù lưng chúi đầu về trước.',
      concentricDetail: '1–1.5 giây · Thở ra, đạp cả hai bàn chân xuống sàn giữ tạ áp sát ngực đẩy người đứng thẳng lên.',
      mindMuscleCue: 'Quả tạ trước ngực đóng vai trò đối trọng giúp thân thẳng hơn — hãy tận dụng để ngồi xuống sâu hơn nữa.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gù lưng trên để tạ trôi xa khỏi ngực hoặc để hai gối chụm vào trong khi đứng lên.',
          risk: 'Căng cơ lưng trên và tăng lực xoắn lên khớp gối.',
          fix: 'Giữ quả tạ chạm nhẹ xương ức suốt bài và chủ động mở hai gối theo hướng mũi chân.',
        ),
      ],
    ),
    'ROMANIAN_DEADLIFT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng cầm đòn tạ trước đùi rộng bằng vai, mở khóa nhẹ đầu gối (~15°) và giữ nguyên góc gối này suốt bài.',
        'Khép nhẹ bả vai ra sau và giữ ngực mở.',
      ],
      eccentricDetail: '3 giây · Hít sâu, đẩy hông trượt thẳng ra phía sau (Hip Hinge) để tạ lướt sát dọc đùi xuống ngang giữa ống đồng.',
      isometricDetail: '0.5–1 giây · Tạm dừng khi cơ đùi sau căng hết biên độ và thân song song ~75° (không cần chạm đất).',
      concentricDetail: '1.5 giây · Thở ra, siết cơ mông & đùi sau kéo hông tiến về trước để đứng thẳng.',
      mindMuscleCue: 'Tưởng tượng đang dùng mông đẩy đóng một cánh cửa phía sau — tuyệt đối không gập gối sâu biến thành Squat.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đưa thanh tạ trôi xa khỏi ống chân và hạ quá thấp làm cong lưng dưới.',
          risk: 'Tải trọng dồn 100% lên thắt lưng thay vì đùi sau.',
          fix: 'Dừng ngay khi hông không còn đẩy lùi được nữa và luôn giữ đòn tạ sát da chân.',
        ),
      ],
    ),
    'LEG_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi tựa mông & lưng dưới áp sát hoàn toàn vào đệm tựa máy 45°.',
        'Đặt hai bàn chân rộng bằng vai ở nửa dưới/giữa bàn đạp, mở chốt an toàn.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ bệ đạp xuống sâu tới khi góc gối đạt ~90° mà mông vẫn dán chặt ghế.',
      isometricDetail: '0.5 giây · Giữ tại đáy hành trình trước khi chuyển hướng đẩy.',
      concentricDetail: '1–1.5 giây · Thở ra, đạp đều cả gót và mũi chân đẩy bệ lên gần thẳng (~95% biên độ).',
      mindMuscleCue: 'KHÔNG bao giờ khóa thẳng khớp gối 180° ở đỉnh để tránh nguy hiểm cho khớp gối.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hạ bệ quá sâu làm cuộn mông rời khỏi đệm tựa hoặc duỗi khóa cứng khớp gối ở đỉnh.',
          risk: 'Ép gập đốt sống thắt lưng cấp tính và quá tải khớp gối.',
          fix: 'Dừng độ sâu ngay trước khi hông có xu hướng nhấc khỏi đệm và giữ gối hơi mềm ở đỉnh.',
        ),
      ],
    ),
    'WALKING_LUNGE': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng cầm hai quả tạ đơn hai bên thân, chân rộng bằng hông.',
        'Mắt nhìn thẳng phía trước, siết nhẹ cơ bụng giữ thân thẳng đứng.',
      ],
      eccentricDetail: '2 giây · Hít sâu, bước một chân vừa phải về trước và hạ gối sau xuống cách sàn ~2–3 cm (gối tạo 90°-90°).',
      isometricDetail: '0.5 giây · Giữ thăng bằng ổn định ở đáy trước khi đẩy bước tiếp.',
      concentricDetail: '1 giây · Thở ra, đạp mạnh cả bàn chân trước (ưu tiên gót & giữa bàn chân) đứng dậy bước chân sau lên.',
      mindMuscleCue: 'Hơi nghiêng nhẹ thân 10° nếu muốn vào Mông nhiều hơn, giữ thẳng lưng 90° để vào Đùi trước.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đầu gối chân trước đổ chụm vào trong (Knee Valgus) và gập thân quá mức về trước.',
          risk: 'Tăng lực xoắn lên sụn chêm, dây chằng chéo trước (ACL) và khớp gối.',
          fix: 'Mở gối chân trước hướng thẳng theo mũi bàn chân thứ hai, giữ thân dựng thẳng tự nhiên.',
        ),
      ],
    ),
    'LEG_CURL_MACHINE': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm sấp trên máy, điều chỉnh con lăn nằm ngay trên gót Achilles (ngay dưới bắp chân).',
        'Ấn chặt hông xuống nệm máy và nắm chặt hai tay cầm phía trước.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, duỗi hai chân xuống từ từ giữ căng nhẹ đùi sau.',
      isometricDetail: '0.5 giây · Giữ tại vị trí chân gần thẳng nhưng không thả lỏng hoàn toàn khớp gối.',
      concentricDetail: '1 giây · Thở ra, cuộn gót chân tiến sát về phía mông đồng thời ép hông bám sát đệm.',
      mindMuscleCue: 'Giữ hông dán chặt mặt đệm — không để mông nhô cao lên theo nhịp cuộn chân.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhấc hông bổng khỏi nệm mỗi lần gập chân lên.',
          risk: 'Cơ gập hông và lưng dưới bù trừ gây đau thắt lưng.',
          fix: 'Siết cơ bụng/mông ép sát xương mu vào đệm và hạ nhẹ mức tạ.',
        ),
      ],
    ),
    'STANDING_CALF_RAISE': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng đặt phần ụ mũi bàn chân vững trên mép bục kê để hai gót chân treo tự do phía sau.',
        'Đặt hai đệm vai chắc chắn trên cầu vai, tay nắm tay vịn phía trước và giữ hai đầu gối thẳng tự nhiên.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, hạ chậm hai gót chân xuống sâu dưới mép bục để cơ bắp chân giãn hết biên độ.',
      isometricDetail: '1 giây · Bắt buộc dừng giữ đủ 1 giây ở điểm căng nhất dưới đáy nhằm triệt tiêu lực bật của gân Achilles.',
      concentricDetail: '1–1.5 giây · Thở ra, đạp mạnh ụ mũi bàn chân nhón gót lên cao tối đa và siết cứng bắp chân 0.5 giây ở đỉnh.',
      mindMuscleCue: 'Tuyệt đối không bật nảy như lò xo — cơ bắp chân đáp ứng tốt nhất với nhịp kéo giãn sâu + giữ đáy 1 giây.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhún quá nhanh biên độ ngắn ở trên (nảy gân Achilles) mà không hạ sâu gót chân.',
          risk: 'Mất kích thích phì đại cơ Gastrocnemius và dễ gây viêm gân gót chân.',
          fix: 'Hạ chậm 3 giây cho gót xuống hết tầm dưới mép bục, dừng 1 giây rồi nhón hết cỡ lên đỉnh.',
        ),
      ],
    ),
    'PLANK': ExerciseCoachingGuide(
      setupSteps: [
        'Chống hai cẳng tay song song trên thảm sao cho khuỷu tay nằm ngay dưới đường thẳng của vai.',
        'Mũi chân chống vững, gồng chặt cơ bụng, cơ đùi trước và cơ mông cùng lúc.',
      ],
      eccentricDetail: 'Nhịp thở đều 3s · Hít sâu qua mũi vào khoang bụng trong khi vẫn giữ khung xương ổn định.',
      isometricDetail: 'Giữ liên tục 30–60s · Thân từ đầu, vai, hông tới gót chân tạo thành một đường thẳng vững chắc.',
      concentricDetail: 'Thở ra dứt khoát · Kéo nhẹ tưởng tượng khuỷu tay về phía mũi chân để tăng áp lực siết core.',
      mindMuscleCue: 'Hơi cuộn nhẹ xương cụt xuống sàn để bảo vệ thắt lưng và kích hoạt sâu cơ ngang bụng.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Sụp võng thắt lưng xuống thảm và rướn ngẩng cổ nhìn về trước.',
          risk: 'Tăng áp lực chèn ép đĩa đệm thắt lưng (Lumbar Hyperlordosis) và căng cơ cổ.',
          fix: 'Cuộn nhẹ xương chậu (Posterior Pelvic Tilt), siết cứng bụng–mông và giữ mắt nhìn xuống sàn.',
        ),
      ],
    ),
    'HANGING_LEG_RAISE': ExerciseCoachingGuide(
      setupSteps: [
        'Treo người tự nhiên trên xà đơn, hai tay nắm rộng hơn vai một chút.',
        'Hạ bả vai xuống giữ người đứng yên không lắc trước–sau.',
      ],
      eccentricDetail: '2.5 giây · Hít sâu, hạ thẳng hoặc hơi co nhẹ hai chân xuống từ từ mà không đánh võng ra sau.',
      isometricDetail: '0.5 giây · Hãm đà ở điểm dưới cùng, giữ lõi căng trước khi nâng lượt mới.',
      concentricDetail: '1–1.5 giây · Thở ra, cuộn xương chậu nâng hai chân lên cao ngang hoặc vượt góc 90° trước bụng.',
      mindMuscleCue: 'Bí quyết vào bụng dưới: phải CUỘN XƯƠNG CHẬU (nhấc mông tiến về phía rốn) chứ không chỉ nhấc đùi.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đu người lấy đà ra sau rồi vung mạnh hai chân lên.',
          risk: 'Cơ gập hông (Hip Flexors) làm hết việc và gây mỏi vai/cột sống.',
          fix: 'Hạ chậm rãi và dừng 0.5s mỗi rep ở đáy để triệt tiêu toàn bộ quán tính đung đưa.',
        ),
      ],
    ),
    'KETTLEBELL_SWING': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng hai chân rộng hơn vai, hai tay nắm chắc quai tạ ấm Kettlebell ở phía trước thân.',
        'Khóa nhẹ xương bả vai, gồng bụng và giữ cột sống thành một đường thẳng từ đầu tới xương cụt.',
      ],
      eccentricDetail: '1.5 giây · Hít sâu qua mũi, chờ tạ rơi gần tới hông mới đẩy mạnh hông ra sau (Hip Hinge) để dẫn tạ lọt giữa hai đùi trên.',
      isometricDetail: '0.2 giây · Đổi hướng tức thì ở đáy bản lề hông với cẳng chân gần thẳng đứng và cẳng tay chạm mặt trong đùi.',
      concentricDetail: '0.5–1 giây · Thở mạnh dứt khoát, siết bùng nổ cơ mông và đùi sau đẩy hông thẳng tiến về trước giúp tạ bay ngang vai.',
      mindMuscleCue: 'Đây là bài tập BẢN LỀ HÔNG bùng nổ (Horizontal Hip Snap) — hai tay chỉ như sợi dây giữ tạ, tuyệt đối không nhấc bằng vai.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ngồi Squat gập sâu gối hoặc gập khuỷu tay cố nâng quả tạ lên cao ngang mặt.',
          risk: 'Làm mất lực phát động của chuỗi cơ sau (Mông/Đùi sau) và gây mỏi vai trước/thắt lưng.',
          fix: 'Đẩy hông thật mạnh về sau thay vì hạ thấp gối, giữ cánh tay thẳng thả lỏng để lực bật hông tự đẩy tạ lên ngang ngực.',
        ),
      ],
    ),
    'WIDE_GRIP_PULLUP': ExerciseCoachingGuide(
      setupSteps: [
        'Treo người tự nhiên trên xà đơn với khoảng cách tay rộng hơn vai ~1.3–1.5 lần.',
        'Hạ vai xuống (Depress Scapula) rời xa tai và gồng nhẹ lõi để thân không đung đưa.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, duỗi tay hạ người xuống có kiểm soát tới khi cánh tay gần thẳng hết cỡ.',
      isometricDetail: '0.5 giây · Tạm dừng nhẹ ở vị trí treo chuẩn (Dead Hang chủ động) mà không thả lỏng khớp vai.',
      concentricDetail: '1–1.5 giây · Thở ra, kéo khuỷu tay xuống hướng về hông để đưa ngực trên tiến sát thanh xà.',
      mindMuscleCue: 'Đừng nghĩ đến việc kéo bằng bàn tay — hãy tưởng tượng đang nhấn hai khuỷu tay xuống túi quần sau.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Vung chân lấy đà (Kipping) và rụt vai sát mang tai khi kéo.',
          risk: 'Lãng phí kích thích cơ xô và dễ căng khớp vai/khuỷu tay.',
          fix: 'Duỗi mũi chân hơi chếch về trước (Hollow Body), giữ nhịp đi chậm và ổn định.',
        ),
      ],
    ),
    'STRAIGHT_ARM_CABLE_PULLDOWN': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng cách ròng rọc cao 1 bước chân, gập hông nhẹ ~20° giữ lưng phẳng.',
        'Nắm thanh thẳng ngang vai, khóa khuỷu tay chỉ hơi cong ~10° suốt bài.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, đưa thẳng hai tay lên cao ngang tầm trán để kéo giãn hết phần xô ngoài.',
      isometricDetail: '0.5 giây · Cảm nhận dải cơ từ nách xuống hông căng rõ rệt tại điểm cao nhất.',
      concentricDetail: '1–1.5 giây · Thở ra, quét thẳng cánh tay xuống chạm đùi trước đồng thời siết mạnh xô.',
      mindMuscleCue: 'Giữ cẳng tay và tay sau như thanh nối cứng — chỉ quay quanh trục khớp vai.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gập khuỷu tay kéo xuống sát ngực giống động tác đẩy tay sau.',
          risk: 'Cơ tay sau gánh tải thay cho cơ lưng xô.',
          fix: 'Khóa nhẹ góc khuỷu tay ~10° và kéo theo vòng cung lớn chạm đùi.',
        ),
      ],
    ),
    'INCLINE_DUMBBELL_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi tựa lưng trên ghế dốc 45°, để hai cánh tay thả thõng tự nhiên thẳng đứng ra phía sau thân.',
        'Xoay lòng bàn tay hướng về trước, lưng áp chặt đệm ghế.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ tạ từ từ về phía sàn để kéo giãn tối đa đầu dài bắp tay trước.',
      isometricDetail: '0.5–1 giây · Tạm dừng nhẹ khi hai cánh tay buông thõng phía sau thân, cảm nhận đầu dài bắp tay căng mạnh.',
      concentricDetail: '1–1.5 giây · Thở ra, cuốn cẳng tay lên mà không kéo khuỷu tay chạy về trước.',
      mindMuscleCue: 'Giữ bắp tay trên áp cố định phía sau đường trục thân để tối đa hóa độ kéo giãn.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Kéo hai khuỷu tay trượt lên phía trước ngực và nhấc đầu khỏi ghế.',
          risk: 'Biến bài tập thành cuốn tạ thường và mất tác dụng kéo giãn đầu dài.',
          fix: 'Giảm tạ nhẹ hơn bài đứng 20%, nhấn vai & đầu sát đệm ghế.',
        ),
      ],
    ),
    'SKULL_CRUSHER': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa trên ghế phẳng, hai chân đạp chắc xuống sàn, đưa thanh tạ lên thẳng trên vai.',
        'Hơi ngả cánh tay trên về phía đầu ~15° so với phương thẳng đứng để giữ cơ tay sau luôn căng.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, gập khuỷu tay hạ thanh tạ về phía sau đỉnh trán (cách trán ~3–5 cm).',
      isometricDetail: '0.5 giây · Giữ góc cánh tay trên cố định phía sau đầu ở điểm giãn sâu nhất.',
      concentricDetail: '1–1.5 giây · Thở ra, duỗi thẳng cẳng tay đẩy tạ trở lại vị trí đỉnh trên vai.',
      mindMuscleCue: 'Giữ hai khuỷu tay hướng song song về phía trần nhà — không để mở loe sang hai bên.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xòe rộng hai khuỷu tay sang ngang hoặc thả tạ lao sát mặt.',
          risk: 'Gây đau nhức gân khuỷu tay (Triceps Tendonitis) và mất an toàn.',
          fix: 'Khép khuỷu tay rộng bằng vai và kiểm soát chậm pha hạ thanh tạ qua đỉnh đầu.',
        ),
      ],
    ),
    'LEG_EXTENSION': ExerciseCoachingGuide(
      setupSteps: [
        'Chỉnh tựa lưng sao cho kheo gối khớp đúng tâm trục xoay của máy.',
        'Đặt con lăn ngay trên cổ chân trước (không đè lên mu bàn chân), tay nắm chặt hai tay vịn.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ cẳng chân xuống chậm rãi tới góc gập ~90°.',
      isometricDetail: '0.5–1 giây · Siết cứng cơ đùi trước trong 0.5–1 giây ngay tại đỉnh khi chân duỗi thẳng.',
      concentricDetail: '1 giây · Thở ra, đá thẳng cẳng chân lên đều cả hai chân mà không nhấc mông khỏi ghế.',
      mindMuscleCue: 'Giữ mũi chân hướng thẳng lên trên và cảm nhận giọt nước cơ đùi trước (VMO) gần gối siết chặt.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đá giật mạnh tạ lên bằng quán tính rồi thả rơi tự do.',
          risk: 'Gây áp lực xé lên khớp bánh chè và gân gối.',
          fix: 'Giảm mức tạ và thực hiện nhịp 1s lên – 1s giữ đỉnh – 2.5s hạ.',
        ),
      ],
    ),
    'SEATED_LEG_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi tựa lưng thẳng, khóa đệm đè đùi chắc chắn ngay trên đầu gối.',
        'Đặt con lăn nằm dưới gót Achilles, mũi chân hướng lên.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, nhả chân duỗi ra trước hết cỡ để kéo giãn tối đa cơ đùi sau ở tư thế ngồi.',
      isometricDetail: '0.5 giây · Giữ thẳng gối kiểm soát ở phía trước.',
      concentricDetail: '1 giây · Thở ra, kéo mạnh gót chân xuống dưới gầm ghế và giữ 0.5s ở đáy.',
      mindMuscleCue: 'Độ giãn ở bài ngồi lớn hơn bài nằm — tận dụng nhịp hạ lên chậm để tăng phì đại đùi sau.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đổ người về trước nhấc lưng khỏi tựa ghế khi kéo tạ nặng.',
          risk: 'Làm lỏng chốt đùi và giảm lực kéo giãn cơ đùi sau.',
          fix: 'Ép lưng sát đệm tựa, dùng hai tay nắm chặt tay cầm khóa đùi.',
        ),
      ],
    ),
    'BARBELL_HIP_THRUST': ExerciseCoachingGuide(
      setupSteps: [
        'Tựa cạnh dưới bả vai lên ghế phẳng, đặt thanh đòn có đệm mút ngay trên nếp gấp hông.',
        'Đặt hai bàn chân phẳng trên sàn sao cho khi đẩy lên đỉnh, cẳng chân vuông góc 90° với mặt sàn.',
      ],
      eccentricDetail: '2 giây · Hít sâu, hạ mông xuống gần sàn đồng thời giữ cằm hơi thu về ngực.',
      isometricDetail: '1 giây · Dừng giữ mạnh ở đỉnh khi thân từ gối tới vai tạo thành đường thẳng ngang.',
      concentricDetail: '1 giây · Thở ra, đạp gót chân đẩy hông lên cao và cuộn nhẹ xương chậu siết căng tối đa cơ mông.',
      mindMuscleCue: 'Mắt luôn nhìn hơi chếch về phía đầu gối giúp cột sống trung tính, không ngửa cổ ra sau.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đẩy hông quá cao bằng cách ưỡn võng lưng dưới và ngửa cổ ra sau.',
          risk: 'Đau thắt lưng cấp và cơ mông không đạt độ co siết cực đại.',
          fix: 'Cuộn nhẹ xương sườn xuống rốn (Posterior Pelvic Tilt) ở đỉnh thay vì ưỡn lưng.',
        ),
      ],
    ),
    'CABLE_GLUTE_KICKBACK': ExerciseCoachingGuide(
      setupSteps: [
        'Đeo đai cổ chân vào trụ cáp thấp, đứng đối diện máy cách 1 cánh tay, hai tay vịn vững vào khung máy.',
        'Nghiêng nhẹ thân 20° và giữ cột sống khóa cứng cố định.',
      ],
      eccentricDetail: '2 giây · Hít sâu, đưa chân đá trả về ngang vị trí chân trụ.',
      isometricDetail: '0.5–1 giây · Giữ chân đá thẳng ra sau hơi chếch ngoài 15° và siết căng đỉnh cơ mông.',
      concentricDetail: '1 giây · Thở ra, đạp gót chân ra phía sau vừa tầm mà không làm võng lưng.',
      mindMuscleCue: 'Chỉ đá tới góc ~30–40° phía sau — qua mốc đó toàn bộ chuyển động sẽ do lưng dưới gánh.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đá chân quá cao ra sau khiến thắt lưng võng cong rõ rệt.',
          risk: 'Chèn ép đốt sống thắt lưng và mất cô lập cơ mông.',
          fix: 'Siết chặt cơ bụng giữ lưng cố định và dừng biên độ ngay khi cơ mông siết cứng nhất.',
        ),
      ],
    ),
    'CABLE_CRUNCH': ExerciseCoachingGuide(
      setupSteps: [
        'Quỳ trên thảm cách trụ ròng rọc cao ~60–70 cm, nắm hai đầu dây thừng đặt cố định sát hai bên thái dương/trán.',
        'Giữ hông ngồi cao ổn định (không hạ mông ngồi lên gót chân).',
      ],
      eccentricDetail: '2 giây · Hít sâu, ngẩng nhẹ ngực để dải cơ bụng duỗi căng dài.',
      isometricDetail: '0.5–1 giây · Giữ siết chặt múi bụng ở điểm gập khuỷu tay hướng sát đầu gối.',
      concentricDetail: '1–1.5 giây · Thở hết hơi ra, cuộn tròn đốt sống lưng trên kéo khuỷu tay hướng xuống gần đùi.',
      mindMuscleCue: 'Khớp hông phải bất động như bản lề khóa — chỉ gập thân trên như đang cuộn một tấm thảm.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ngồi thụp mông về phía gót chân bằng lực gập hông hoặc kéo dây bằng hai cánh tay.',
          risk: 'Cơ gập hông & tay sau làm thay cơ bụng, dây cáp dễ cọ sát vào đầu/mặt.',
          fix: 'Khóa cố định hông vuông góc, giữ dây cách trán vài cm và tập trung cuộn ngực về phía xương chậu.',
        ),
      ],
    ),
    'INCLINE_BARBELL_BENCH_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Chỉnh tựa ghế dốc lên góc 30–35° vừa đủ để tập trung vào sợi ngực trên (Clavicular Head) mà không dồn hết vào vai.',
        'Đạp chắc hai bàn chân xuống sàn, ép chặt hai bả vai xuống ghế và nắm đòn rộng hơn vai một chút.',
      ],
      eccentricDetail: '2–3 giây · Hít sâu, hạ thanh đòn có kiểm soát chạm nhẹ vùng ngực trên (dưới xương đòn 3–5 cm), khuỷu khép 45–60°.',
      isometricDetail: '0.5 giây · Dừng nhẹ không bật nảy trên ngực, giữ cổ tay thẳng đứng vuông góc mặt sàn.',
      concentricDetail: '1–1.5 giây · Thở ra dứt khoát, đẩy đòn theo quỹ đạo hơi chéo lên ngay phía trên vai.',
      mindMuscleCue: 'Tưởng tượng bóp hai bắp tay trong hướng vào nhau để ép sợi ngực trên hoạt động tối đa.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xòe khuỷu tay ngang 90° và để thanh đòn trôi cao về phía cổ họng.',
          risk: 'Chèn ép gân cơ chóp xoay (Shoulder Impingement) và nguy cơ mất kiểm soát vùng cổ.',
          fix: 'Khép khuỷu tay ~45–60° so với thân, luôn đưa thanh đòn hạ đúng đường ngang ngực trên.',
        ),
      ],
    ),
    'DECLINE_BARBELL_BENCH_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Móc chặt hai cổ chân vào đệm cố định của ghế dốc xuống (-15° đến -20°).',
        'Khóa hai bả vai xuống đệm ghế, nắm đòn chắc với ngón cái vòng khóa thanh đòn (Full Grip).',
      ],
      eccentricDetail: '2–3 giây · Hít vào giữ chặt ngực, hạ thanh đòn theo phương thẳng đứng xuống vùng ngực dưới (Sternum thấp).',
      isometricDetail: '0.5 giây · Chạm nhẹ ngực dưới với khuỷu khép ~45–55°, tuyệt đối không thả nảy.',
      concentricDetail: '1–1.5 giây · Thở ra, đạp mạnh đẩy thanh đòn thẳng lên vị trí khóa nhẹ ngay trên ngực.',
      mindMuscleCue: 'Gồng chặt cơ ngực dưới để kéo hai cánh tay khép về đường giữa thân người.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xòe khuỷu 90° và bật nảy thanh đòn lên khỏi xương ức.',
          risk: 'Chấn thương bao khớp vai trước và đụng giập xương sườn/xương ức.',
          fix: 'Giữ góc khuỷu 45–55° và dừng 0.5 giây có kiểm soát ở điểm chạm ngực dưới.',
        ),
      ],
    ),
    'DUMBBELL_CHEST_FLY': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa vững trên ghế phẳng, hai tay nâng tạ hướng lòng bàn tay vào nhau với khuỷu hơi chùng cố định ~15–20°.',
        'Ép bả vai xuống ghế và hơi ưỡn nhẹ lồng ngực trước khi mở tay.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, mở rộng hai vòng cung tay sang ngang cho đến khi tạ ngang độ cao mặt phẳng ngực/vai.',
      isometricDetail: '0.5–1 giây · Giữ cảm giác căng giãn sợi ngực, giữ nguyên góc cong khuỷu tay.',
      concentricDetail: '1–1.5 giây · Thở ra, ép hai khuỷu tay vòng cung khép lại hướng vào nhau như ôm một thân cây lớn.',
      mindMuscleCue: 'Dùng cơ ngực kéo hai cùi chỏ lại gần nhau chứ không chạm va hai quả tạ.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hạ tạ tụt sâu quá mặt phẳng vai và duỗi thẳng đơ khớp khuỷu tay.',
          risk: 'Căng rách cơ ngực lớn tại điểm bám xương cánh tay và đau mặt trước vai.',
          fix: 'Giữ khuỷu hơi chùng 15–20° cố định và dừng hạ khi bắp tay trên song song mặt sàn.',
        ),
      ],
    ),
    'PEC_DECK_FLY': ExerciseCoachingGuide(
      setupSteps: [
        'Chỉnh độ cao ghế sao cho khi cầm tay nắm, cánh tay nằm song song mặt sàn ngang giữa ngực.',
        'Tựa sát lưng và đầu vào đệm, ép bả vai xuống thấp không nhún vai.',
      ],
      eccentricDetail: '2–3 giây · Hít vào, mở chậm hai cần máy ra cho tới khi ngực căng sâu ngang vai.',
      isometricDetail: '0.5–1 giây · Dừng giữ siết cứng hai bên bầu ngực ở điểm hai tay khép sát trước mặt.',
      concentricDetail: '1–1.5 giây · Thở ra, dùng cơ ngực ép mạnh hai cần máy tiến vào giữa.',
      mindMuscleCue: 'Dán lưng sát đệm và ép từ khuỷu tay hướng vào tâm ngực.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhổm vai chồm về trước để kéo hai tay chạm nhau và thả tay trôi quá sâu về sau.',
          risk: 'Cơ vai trước cướp hết lực ép ngực và làm giãn quá mức bao khớp vai.',
          fix: 'Giữ hai vai ép chặt vào đệm ghế suốt cả hiệp, dừng mở ở góc ~180° ngang thân.',
        ),
      ],
    ),
    'DUMBBELL_PULLOVER': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa dọc trên ghế phẳng, hai tay tạo hình kim cương đỡ chắc dưới mặt đĩa trên của một quả tạ đơn.',
        'Gồng chặt cơ bụng ép thắt lưng ổn định trên đệm ghế, khuỷu hơi cong nhẹ ~15°.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu mở rộng lồng ngực, hạ tạ vòng cung qua đầu về sau tới ngang độ cao mặt ghế.',
      isometricDetail: '0.5 giây · Cảm nhận độ kéo giãn dài suốt từ xô tới ngực trên trước khi kéo lại.',
      concentricDetail: '1.5 giây · Thở ra, gồng cơ xô và ngực kéo tạ vòng cung trở lại vị trí trên ngực.',
      mindMuscleCue: 'Khóa cố định góc khuỷu tay và kéo bằng cách nhấn hai nách xuống hướng về hông.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Võng thắt lưng khỏi ghế và gập sâu khuỷu tay biến thành đẩy tay sau.',
          risk: 'Căng thắt lưng dưới và mất hoàn toàn tác dụng giãn xô – lồng ngực.',
          fix: 'Gồng cơ bụng giữ lưng dưới sát ghế, chỉ gập khuỷu nhẹ 15–20° cố định.',
        ),
      ],
    ),
    'T_BAR_ROW': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng hai chân kẹp hai bên thanh đòn chữ T, chùng nhẹ đầu gối và đẩy hông ra sau gập thân ~40°.',
        'Giữ lưng phẳng thẳng tự nhiên từ gáy tới xương cụt và nắm chắc tay cầm chữ V.',
      ],
      eccentricDetail: '2–2.5 giây · Hít vào, hạ tạ xuống có kiểm soát để hai xương bả vai mở trượt nhẹ về trước.',
      isometricDetail: '0.5–1 giây · Ép chặt hai bả vai vào giữa cột sống khi tay cầm chạm sát bụng dưới/ngực.',
      concentricDetail: '1–1.5 giây · Thở ra dứt khoát, kéo khuỷu tay sát sườn hướng lên trần.',
      mindMuscleCue: 'Cố định góc lưng ~40°, chỉ kéo khuỷu tay hướng lên trần như đang gài túi quần.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Cong gù lưng dưới và giật thẳng thân đứng dậy lấy đà khi kéo tạ nặng.',
          risk: 'Thoát vị đĩa đệm L4–L5 do lực cắt lớn trên cột sống thắt lưng.',
          fix: 'Giảm bớt mức tạ, siết chặt bụng giữ góc lưng không đổi và dừng nửa giây ở đỉnh.',
        ),
      ],
    ),
    'CHEST_SUPPORTED_DUMBBELL_ROW': ExerciseCoachingGuide(
      setupSteps: [
        'Chỉnh ghế dốc 30–40°, nằm úp sao cho phần ngực trên chạm vào mép trên của đệm tựa.',
        'Hai chân tỳ chắc xuống sàn hoặc bệ ghế, hai tay cầm tạ đơn thả thẳng vuông góc sàn.',
      ],
      eccentricDetail: '2.5 giây · Hít sâu, hạ tạ xuống chậm cho cơ xô và lưng giữa giãn hết biên độ.',
      isometricDetail: '0.5–1 giây · Ép chặt hai bả vai vào nhau ở đỉnh động tác, ngực vẫn tỳ sát đệm.',
      concentricDetail: '1–1.5 giây · Thở ra, kéo khuỷu tay chếch ra sau hướng về phía hông.',
      mindMuscleCue: 'Dán chặt xương ức vào đệm ghế — không dùng lưng dưới hay ngực nhổm dậy trợ lực.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhổm phần ngực rời khỏi đệm ghế và giật vai theo quán tính.',
          risk: 'Làm mất lợi thế cô lập lưng trên an toàn và tăng nguy cơ căng cơ cổ/vai.',
          fix: 'Luôn nhấn phần ngực tiếp xúc hoàn toàn với đệm ghế suốt toàn bộ rep.',
        ),
      ],
    ),
    'BARBELL_SHRUG': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng hai chân rộng bằng hông, nắm thanh đòn thẳng tay ngay trước đùi với khoảng cách rộng hơn hông.',
        'Giữ khuỷu tay thẳng (chùng nhẹ rất ít), mắt nhìn thẳng về trước.',
      ],
      eccentricDetail: '2 giây · Hít vào, thả hạ vai xuống hết mức để cơ cầu vai giãn hoàn toàn.',
      isometricDetail: '1 giây · Giữ đỉnh nhún tối đa, siết cứng cơ cầu vai trên ngay dưới dái tai.',
      concentricDetail: '1 giây · Thở ra, nhún thẳng hai đầu vai lên theo phương thẳng đứng hướng về phía tai.',
      mindMuscleCue: 'Chỉ chuyển động thẳng đứng LÊN – XUỐNG như thang máy; không quay tròn khớp vai.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xoay tròn khớp vai và hơi ngả người ra sau để giật tạ nặng.',
          risk: 'Chèn ép gân chóp xoay khi khớp vai xoay dưới tải trọng nặng.',
          fix: 'Đứng thẳng lưng giữ cánh tay buông thõng như dây cáp, chỉ nhún thẳng vai lên trên.',
        ),
      ],
    ),
    'DUMBBELL_SHRUG': ExerciseCoachingGuide(
      setupSteps: [
        'Cầm hai quả tạ đơn ở hai bên hông (lòng bàn tay hướng vào đùi), đứng thẳng gồng nhẹ cơ lõi.',
        'Hơi ưỡn ngực, thả lỏng vai xuống thấp làm vị trí xuất phát.',
      ],
      eccentricDetail: '2 giây · Hít vào, kiểm soát hạ hai vai xuống sâu tránh để tạ giật rơi tự do.',
      isometricDetail: '1 giây · Giữ 1 giây siết cứng hai bên cầu vai ở điểm cao nhất.',
      concentricDetail: '1 giây · Thở ra, nhún thẳng hai vai hướng lên hai bên tai.',
      mindMuscleCue: 'Khóa thẳng khớp khuỷu — hãy tưởng tượng hai cánh tay chỉ là móc sắt treo tạ.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gập khuỷu tay và xoay tròn vai về phía trước khi hạ tạ.',
          risk: 'Mất tải vào cơ Traps và gây căng tức bao khớp vai trước.',
          fix: 'Giữ hai tay buông thẳng bên hông và chỉ nhún vai theo phương thẳng đứng.',
        ),
      ],
    ),
    'ARNOLD_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi tựa sát lưng vào ghế dốc đứng (~85°), giữ hai tạ đơn ngay trước vai trên với lòng bàn tay hướng về phía mặt.',
        'Khóa chặt cơ lõi ép lưng dưới ổn định trên đệm tựa, không võng lưng.',
      ],
      eccentricDetail: '2.5 giây · Hít vào, hạ tạ xuống đồng thời xoay lòng bàn tay khép dần quay về hướng mặt.',
      isometricDetail: '0.5 giây · Dừng nhẹ trước cằm/ngực trên với khuỷu tay khép gọn phía trước thân.',
      concentricDetail: '1.5 giây · Thở ra, vừa đẩy lên vừa xoay mở lòng bàn tay hướng về trước cho tới gần đỉnh đầu.',
      mindMuscleCue: 'Chuyển động xoay và đẩy phải quyện mượt thành một đường xoắn liên tục.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Võng ngửa lưng dưới khỏi ghế đệm và đẩy giật nhanh bỏ qua pha xoay trước mặt.',
          risk: 'Chèn ép đốt sống thắt lưng và bỏ lỡ kích thích vào bó vai trước/giữa.',
          fix: 'Giảm nhẹ tạ so với Shoulder Press thường, dán chặt lưng vào đệm và xoay đủ nhịp.',
        ),
      ],
    ),
    'DUMBBELL_REAR_DELT_FLY': ExerciseCoachingGuide(
      setupSteps: [
        'Đẩy hông ra sau gập thân trên gần song song sàn (~70°), giữ lưng phẳng và gối chùng nhẹ.',
        'Cầm hai tạ đơn nhẹ thả buông xuống ngay dưới ngực, khuỷu hơi cong cố định.',
      ],
      eccentricDetail: '2 giây · Hít vào, hạ chậm tạ về dưới ngực không để va chạm mạnh hay văng quán tính.',
      isometricDetail: '0.5–1 giây · Giữ hai tay ngang tầm vai ở đỉnh động tác cảm nhận bó vai sau căng chặt.',
      concentricDetail: '1–1.5 giây · Thở ra, vươn rộng hai tay sang ngang theo hình chữ T như đang quét rộng hai vách tường.',
      mindMuscleCue: 'Đẩy mu bàn tay ra xa thân thay vì cố kéo giật về phía cột sống.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Dùng lực lưng giật đứng người dậy để văng tạ lên cao và nhún cầu vai.',
          risk: 'Cơ lưng dưới và Traps trên gánh hết tải, dễ đau cổ vai gáy.',
          fix: 'Chọn tạ nhẹ vừa kiểm soát, giữ thân bất động và đẩy rộng tay ra hai bên.',
        ),
      ],
    ),
    'DUMBBELL_FRONT_RAISE': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng người, hai chân rộng bằng hông, cầm tạ đơn đặt phía trước đùi trên.',
        'Hạ thấp hai vai xa tai, siết cứng cơ bụng chống lắc thân người.',
      ],
      eccentricDetail: '2 giây · Hít vào, hạ chậm tạ về trước đùi mà không để chạm nảy lấy đà.',
      isometricDetail: '0.5 giây · Dừng giữ khi cánh tay song song mặt sàn ngang đúng tầm vai.',
      concentricDetail: '1 giây · Thở ra, nâng thẳng cánh tay về phía trước lên ngang vai (không cao quá trán).',
      mindMuscleCue: 'Chỉ nâng lên ngang tầm vai; vượt cao hơn sẽ kéo bả vai và Traps vào gánh hộ.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ngả lưng ra sau đẩy hông tới trước để vung tạ lên quá cao vượt đỉnh đầu.',
          risk: 'Chèn ép thắt lưng dưới và cướp lực cơ Delta trước.',
          fix: 'Siết cơ mông và bụng khóa cố định hông, chỉ nâng tạ dừng ở độ cao ngang vai.',
        ),
      ],
    ),
    'BARBELL_UPRIGHT_ROW': ExerciseCoachingGuide(
      setupSteps: [
        'Nắm thanh đòn rộng tối thiểu bằng độ rộng vai (giúp khớp vai xoay ngoài tự nhiên, an toàn hơn nắm hẹp).',
        'Đứng thẳng gồng cơ lõi, giữ thanh đòn sát phía trước đùi trên.',
      ],
      eccentricDetail: '2 giây · Hít vào, hạ thanh đòn thẳng xuống dọc sát thân người.',
      isometricDetail: '0.5 giây · Dừng nhẹ khi khuỷu tay lên ngang tầm vai (thanh đòn ngang ngực trên).',
      concentricDetail: '1–1.5 giây · Thở ra, dẫn lực từ hai khuỷu tay kéo hướng sang ngang và lên trên.',
      mindMuscleCue: 'Dẫn bằng khuỷu tay và DỪNG khi thanh đòn ngang ngực trên để bảo vệ mỏm cùng vai.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nắm hẹp tay sát giữa đòn và kéo cao lên chạm cằm khiến khuỷu vọt cao hơn vai.',
          risk: 'Gây hội chứng kẹt mỏm cùng vai (Shoulder Impingement) rất phổ biến.',
          fix: 'Mở rộng tay nắm bằng vai và chỉ kéo thanh đòn dừng ngang phần ngực trên.',
        ),
      ],
    ),
    'PREACHER_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Chỉnh chiều cao ghế sao cho hai nách tỳ gọn lên mép trên đệm dốc 45°, hai bắp tay áp sát mặt đệm.',
        'Cầm thanh đòn EZ hoặc thanh thẳng thoải mái với cổ tay thẳng.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, hạ tạ chậm xuống tới gần thẳng tay (chừa ~10–15° độ chùng bảo vệ gân nhị đầu).',
      isometricDetail: '0.5 giây · Dừng chủ động ở gần đáy không buông thả giật khớp khuỷu.',
      concentricDetail: '1–1.5 giây · Thở ra, ép chặt bắp tay xuống đệm và cuốn mạnh thanh đòn lên ngang vai.',
      mindMuscleCue: 'Ép hai mặt sau bắp tay dính chặt vào đệm dốc — tuyệt đối không nhổm mông phụ lực.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhổm người khỏi ghế giật tạ lên và buông thẳng giật khớp khuỷu ở đáy.',
          risk: 'Rách/viêm điểm bám gân cơ nhị đầu xa tại nếp gấp khuỷu tay khi tải căng tối đa.',
          fix: 'Luôn giữ chút độ chùng 10–15° an toàn dưới đáy và hạ tạ thật chậm 3 giây.',
        ),
      ],
    ),
    'CONCENTRATION_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi trên mép ghế phẳng mở rộng hai đùi, tỳ mặt sau bắp tay phải vững vào mặt trong đùi phải (trên gối).',
        'Tay trái đặt nhẹ lên đùi trái giữ ổn định thân người, cánh tay cầm tạ thả thẳng tự nhiên.',
      ],
      eccentricDetail: '2.5 giây · Hít vào, hạ chậm quả tạ xuống gần thẳng tay mà vẫn giữ áp lực lên bắp tay trước.',
      isometricDetail: '0.5–1 giây · Xoay nhẹ ngón út hướng lên trên và siết cứng đỉnh chuột tay trước.',
      concentricDetail: '1.5 giây · Thở ra, cuốn tạ lên hướng về phía vai trước trong khi khuỷu giữ bất động.',
      mindMuscleCue: 'Coi bắp tay và mặt trong đùi là một trục hàn chết — chỉ có cẳng tay di chuyển.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Giật ngả thân người về sau (+18°) và nhấc khuỷu rời đùi để quăng tạ lên.',
          risk: 'Biến bài cô lập hoàn hảo thành bài vung tạ toàn thân làm giảm hẳn hiệu quả tay trước.',
          fix: 'Giảm nhẹ mức tạ, khóa chặt bắp tay ép vào đùi và cuốn chậm có kiểm soát.',
        ),
      ],
    ),
    'EZ_BAR_REVERSE_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Nắm thanh đòn EZ hoặc thanh thẳng theo kiểu úp lòng bàn tay hướng xuống đất (Pronated Grip).',
        'Khép hai khuỷu tay sát sườn, giữ cổ tay thẳng hàng tự nhiên với cẳng tay.',
      ],
      eccentricDetail: '2–2.5 giây · Hít vào, hạ tạ xuống chậm giữ cổ tay không bị bẻ gập.',
      isometricDetail: '0.5 giây · Siết cứng nhóm cơ Brachioradialis ở mặt ngoài cẳng tay khi lên đỉnh.',
      concentricDetail: '1–1.5 giây · Thở ra, cuốn thanh đòn lên hướng về ngực trên giữ khuỷu tay tại chỗ.',
      mindMuscleCue: 'Giữ mu bàn tay hướng lên trên và khuỷu cố định bên hông để đánh trúng cơ cẳng tay – Brachialis.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đu đưa lưng và đẩy hai khuỷu tay trôi ra trước khi lên tạ.',
          risk: 'Cơ vai trước gánh hộ và tăng căng thẳng gân duỗi cổ tay (Tennis Elbow).',
          fix: 'Hạ nhẹ tạ, giữ cổ tay thẳng cứng và kẹp sát hai cùi chỏ vào sườn.',
        ),
      ],
    ),
    'DUMBBELL_TRICEP_KICKBACK': ExerciseCoachingGuide(
      setupSteps: [
        'Đẩy hông ra sau gập thân ~60° giữ lưng phẳng (hoặc tỳ một tay lên ghế), nâng bắp tay trên song song với thân người.',
        'Khóa bắp tay trên sát sườn ở vị trí cao ngang lưng, cẳng tay thả vuông góc sàn.',
      ],
      eccentricDetail: '2 giây · Hít vào, gập chậm cẳng tay về vuông góc 90° mà không làm rơi khuỷu tay xuống.',
      isometricDetail: '1 giây · Giữ đỉnh duỗi thẳng cẳng tay ngang thân, siết mạnh toàn bộ bắp tay sau.',
      concentricDetail: '1 giây · Thở ra, đá thẳng cẳng tay về phía sau đến khi cánh tay thành một đường thẳng.',
      mindMuscleCue: 'Khuỷu tay phải được neo cao bằng mặt lưng suốt cả hiệp — chỉ cẳng tay xoay quanh bản lề khuỷu.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đu đưa bắp tay trên lên xuống theo quán tính và vung nhấp nhô thân người.',
          risk: 'Vai sau và lưng xô làm hết việc, cơ tay sau gần như không chịu tải đỉnh.',
          fix: 'Giữ nhẹ mức tạ, nâng cố định khuỷu tay ngang lưng và dừng 1 giây lúc duỗi thẳng.',
        ),
      ],
    ),
    'CABLE_OVERHEAD_TRICEP_EXT': ExerciseCoachingGuide(
      setupSteps: [
        'Quay lưng lại máy cáp đặt ròng rọc ở mức thấp/ngang hông, bước một chân lên trước tạo thế Split Stance vững vàng.',
        'Giơ hai khuỷu tay hướng lên trần sát hai bên đầu, cầm dây thừng phía sau gáy.',
      ],
      eccentricDetail: '2.5 giây · Hít sâu, cho cẳng tay gập sâu xuống sau gáy để kéo giãn tối đa đầu dài cơ tay sau.',
      isometricDetail: '0.5 giây · Giữ gồng chặt cơ bụng không để thắt lưng võng ra trước.',
      concentricDetail: '1–1.5 giây · Thở ra, duỗi thẳng hai cẳng tay hướng lên phía trước trên đầu.',
      mindMuscleCue: 'Giữ hai cùi chỏ chĩa hướng về trước chứ không bè sang hai bên tường.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xòe rộng khuỷu tay sang hai bên và ưỡn cong thắt lưng về trước.',
          risk: 'Căng quá mức khớp vai và tạo áp lực chèn ép vùng thắt lưng.',
          fix: 'Bước thế chân trước chân sau thật chắc, gồng bụng khóa sườn và giữ khuỷu tay khép gọn.',
        ),
      ],
    ),
    'FRONT_SQUAT': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt thanh đòn nằm gọn trên phần thịt vai trước sát cổ, giơ hai khuỷu tay lên cao song song sàn (kiểu Clean Grip hoặc bắt chéo tay).',
        'Đứng chân rộng bằng vai mũi chân mở ~15°, hít sâu nén áp suất ổ bụng.',
      ],
      eccentricDetail: '2.5–3 giây · Đẩy gối về trước và ngồi thẳng đứng xuống sâu sao cho đùi song song hoặc thấp hơn sàn.',
      isometricDetail: '0.5 giây · Giữ khuỷu tay chĩa cao ở đáy Squat, ngực dựng thẳng không đổ sụp.',
      concentricDetail: '1.5 giây · Thở ra dứt khoát, đạp đều cả lòng bàn chân đứng thẳng lên giữ gối mở theo mũi chân.',
      mindMuscleCue: 'Khuỷu tay cao = Lưng thẳng! Chỉ cần giữ khuỷu không chúc xuống là tạ không bao giờ trượt.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gục hai khuỷu tay xuống thấp làm gù lưng trên và gối chụm vào trong (Knee Valgus).',
          risk: 'Thanh đòn rơi trượt về trước gây gập quá tải cổ tay và xoắn khớp gối.',
          fix: 'Chủ động đẩy hai cùi chỏ hướng lên trần suốt quá trình hạ – đứng lên và mở gối sang hai bên.',
        ),
      ],
    ),
    'SUMO_DEADLIFT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng mở rộng chân 1.5–1.8 lần vai, xoay mũi chân chếch 35–45° và kéo ống đồng áp sát thanh đòn.',
        'Mở rộng hai gối sang hai bên hướng thẳng theo mũi chân, nắm thanh đòn thẳng ngay dưới vai.',
      ],
      eccentricDetail: '2 giây · Kiểm soát đẩy hông ra sau, hạ thanh đòn thẳng đứng dọc sát đùi – ống đồng về sàn.',
      isometricDetail: '0.5 giây · Kéo căng thanh đòn (\'Pull the Slack out\') khóa chặt cơ xô trước khi nhấc tạ khỏi sàn.',
      concentricDetail: '1–1.5 giây · Thở ra khi qua gối, \'đạp sàn tách làm đôi\' và đẩy mạnh hông về trước chạm khóa.',
      mindMuscleCue: 'Tưởng tượng dùng hai bàn chân đẩy mạnh tách sàn sang hai bên thay vì cố giật bằng lưng.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hai gối sụp vào trong và giật hông vọt lên trước lưng làm cong thắt lưng.',
          risk: 'Chấn thương khớp háng – dây chằng gối trong (MCL) và thoát vị đĩa đệm lưng dưới.',
          fix: 'Khóa hai đầu gối mở thẳng hàng mũi chân ngay từ lúc lấy hơi (Wedge in) trước khi nhấc tạ.',
        ),
      ],
    ),
    'BULGARIAN_SPLIT_SQUAT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng quay lưng lại ghế phẳng, đặt nhẹ mu bàn chân sau lên đệm ghế làm điểm tựa phụ (~15% trọng lượng).',
        'Bước chân trụ ra trước khoảng 2–2.5 bàn chân, giữ hai tay cầm tạ đơn buông thẳng hai bên hông.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, hạ thẳng hông xuống và hơi lùi về sau đến khi đùi trước song song mặt sàn.',
      isometricDetail: '0.5 giây · Giữ toàn bộ bàn chân trước dán phẳng xuống sàn, gối thẳng hàng mũi chân.',
      concentricDetail: '1–1.5 giây · Thở ra, đạp mạnh qua gót và giữa bàn chân trước đẩy người đứng lên (gần hết gối).',
      mindMuscleCue: '85% trọng lực dồn ở chân trước; chân sau chỉ gác nhẹ để giữ thăng bằng chứ không đạp đẩy.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gối chân trước đổ sụp vào trong (Knee Valgus) và nhón gót rời khỏi sàn.',
          risk: 'Tạo áp lực xoắn rất lớn lên sụn bánh chè và dây chằng chéo khớp gối.',
          fix: 'Dán chặt gót chân trước xuống sàn và chủ động hướng xương bánh chè thẳng theo ngón chân giữa.',
        ),
      ],
    ),
    'HACK_SQUAT_MACHINE': ExerciseCoachingGuide(
      setupSteps: [
        'Áp sát toàn bộ lưng và mông vào đệm tựa máy Hack Squat, tỳ hai vai chắc dưới đệm vai.',
        'Đặt bàn chân phẳng rộng bằng vai ở nửa dưới bàn đạp, mở chốt an toàn.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, hạ chậm xe trượt cho tới khi gập sâu gối hết biên độ an toàn mà mông – gót chân không nhấc rời.',
      isometricDetail: '0.5 giây · Dừng nhẹ dưới đáy không bật nảy bằng khớp gối.',
      concentricDetail: '1.5 giây · Thở ra, đạp đều lòng bàn chân đẩy xe trượt lên (chừa 5° trước khi khóa thẳng gối).',
      mindMuscleCue: 'Dán chặt xương cụt và gót chân vào máy — ép hai gối mở nhẹ sang hai bên suốt pha đẩy.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhấc gót chân trượt trên bàn đạp, nhổm mông khỏi đệm và khóa giật khớp gối ở đỉnh.',
          risk: 'Gây quá tải gân bánh chè (Patellar Tendonitis) và chèn ép khớp gối khi khóa cứng dưới tải nặng.',
          fix: 'Đưa bàn chân tiến cao thêm 3–5 cm nếu gót bị nhấc và dừng lại trước khi đầu gối thẳng đơ.',
        ),
      ],
    ),
    'DUMBBELL_STEP_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Chọn bục cao xấp xỉ độ cao đầu gối (hoặc thấp hơn một chút), đặt trọn cả bàn chân trái vững trên mặt bục.',
        'Cầm hai tạ đơn buông hai bên hông, hơi dồn trọng tâm lên chân trên bục.',
      ],
      eccentricDetail: '2.5–3 giây · Hít vào, hạ thật chậm chân sau xuống chạm nhẹ mũi chân xuống sàn như bước trên thủy tinh.',
      isometricDetail: '0.5 giây · Siết cứng cơ mông và đứng thăng bằng vững trên một chân khi lên đỉnh bục.',
      concentricDetail: '1–1.5 giây · Thở ra, đạp mạnh qua gót và cả lòng bàn chân trên bục kéo thân người thẳng dậy.',
      mindMuscleCue: 'Giữ mũi chân sau hướng lên trên ở mặt đất để ngăn bàn chân sau đạp bật trợ lực gian lận.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Dùng lực búng của chân dưới để nhảy lên và để gối trên bục chụm vào trong.',
          risk: 'Mất tác dụng phát triển mông – đùi chân trụ và gây xoắn khớp gối.',
          fix: 'Hạ chậm chân sau không chạm nảy và mở gối chân trụ thẳng hàng mũi chân.',
        ),
      ],
    ),
    'SEATED_CALF_RAISE': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi thẳng trên ghế, đặt ụ mũi bàn chân lên bệ kê và khóa đệm tỳ ngay phía trên đầu gối (không tỳ lên xương bánh chè).',
        'Mở chốt an toàn, hạ sâu gót chân xuống hết mức để kéo giãn cơ bắp chân sâu (Soleus).',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, hạ thật chậm hai gót chân xuống sâu tối đa dưới mặt bệ kê.',
      isometricDetail: '1 giây · Dừng yên 1 giây ở điểm căng nhất dưới đáy để triệt tiêu độ nảy đàn hồi của gân gót.',
      concentricDetail: '1–1.5 giây · Thở ra, nhón mạnh hai gót chân lên cao nhất có thể và siết cứng 0.5 giây ở đỉnh.',
      mindMuscleCue: 'Bài ngồi tác động chuyên sâu vào cơ Soleus giúp bắp chân dày rộng — hãy chậm rãi và đủ biên độ!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhún giật nhanh như lò xo ở nửa biên độ trên và nhấp nhô lưng lấy đà.',
          risk: 'Kích thích kém cỏi cho cơ Soleus (chủ yếu sợi chậm bền) và dễ viêm gân Achilles.',
          fix: 'Luôn đếm đủ 1 giây dừng im lặng ở điểm đáy kéo giãn trước mỗi lần nhón lên.',
        ),
      ],
    ),
    'FARMERS_WALK': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt hai tạ đơn/tạ xách nặng hai bên thân, ngồi xổm giữ lưng thẳng (kiểu Deadlift) nắm chặt giữa tay cầm và đứng dậy.',
        'Ép bả vai ra sau – xuống thấp, khóa cứng cơ bụng 360° và mắt nhìn thẳng phía trước.',
      ],
      eccentricDetail: 'Bước chậm kiểm soát · Hít thở nông có kiểm soát (Braced Breathing), giữ hai quả tạ không đập vào đùi.',
      isometricDetail: 'Liên tục · Duy trì cột sống thẳng trục và vai mở ngang bằng nhau trên mọi bước chân.',
      concentricDetail: 'Bước tiến · Sải bước ngắn vừa phải với tần suất đều đặn, bám chặt ngón chân xuống sàn.',
      mindMuscleCue: 'Đi như đang đội một ly nước trên đầu — không nghiêng vẹo, không chúi vai về trước.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gù tròn vai chúi người về trước và lắc hông ngang mạnh theo từng bước.',
          risk: 'Chèn ép cột sống thắt lưng – cổ vai gáy và dễ gây trẹo mắt cá khi bước hụt.',
          fix: 'Giảm nhẹ tạ đủ để giữ lồng ngực mở thẳng, bước ngắn và siết cơ mông nhỡ giữ vững khung chậu.',
        ),
      ],
    ),
    'CHEST_DIP': ExerciseCoachingGuide(
      setupSteps: [
        'Chống hai tay chắc chắn lên thanh xà kép, đẩy vai hạ thấp xa mang tai (Scapular Depression).',
        'Hơi co nhẹ gối vắt chân ra sau và chủ động nghiêng thân trên về trước ~25° để nhắm vào ngực dưới.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, hạ thân người xuống từ từ giữ góc nghiêng thân và khuỷu hướng chếch ra sau.',
      isometricDetail: '0.5 giây · Dừng nhẹ khi bắp tay trên song song mặt sàn (góc khuỷu ~90°).',
      concentricDetail: '1–1.5 giây · Thở ra, đạp mạnh lòng bàn tay xuống thanh xà đẩy thân lên khóa nhẹ ở đỉnh.',
      mindMuscleCue: 'Đẩy hai vai rời xa tai suốt cả bài và giữ góc nghiêng ngực ổn định — không lắc chân.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Dựng thẳng thân, rụt vai lên cổ và xòe rộng khuỷu tay khi hạ quá sâu.',
          risk: 'Kéo căng rách bao khớp vai trước và viêm gân cơ ngực/tay sau.',
          fix: 'Nghiêng nhẹ thân 20–30° về trước, khép khuỷu ~40° và dừng hạ ở góc khuỷu 90°.',
        ),
      ],
    ),
    'TRICEP_BENCH_DIP': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt hai lòng bàn tay lên mép ghế phẳng rộng bằng vai (các ngón tay hướng về phía trước), duỗi chân ra trước.',
        'Mở ngực kéo vai ra sau – xuống thấp sao cho lưng lướt ngay sát mép ghế.',
      ],
      eccentricDetail: '2 giây · Hít vào, hạ thẳng hông xuống dọc sát mép ghế cho đến khi bắp tay trên gần song song sàn.',
      isometricDetail: '0.5 giây · Dừng tại góc khuỷu 90° (không hạ sâu quá khiến đầu vai chúi nhô ra trước).',
      concentricDetail: '1 giây · Thở ra, nhấn mạnh gốc bàn tay đẩy thẳng cánh tay lên siết cơ tam đầu.',
      mindMuscleCue: 'Lưng trượt sát mép ghế như có đường ray sau lưng; hông càng xa ghế càng hại khớp vai!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Trôi hông ra xa ghế về phía trước đồng thời sụp vai vào tai và xòe khuỷu.',
          risk: 'Gây chấn thương chèn ép gân vai trước (Anterior Shoulder Impingement) rất cao.',
          fix: 'Giữ mông sát mép ghế trong cả hai pha và giữ hai cùi chỏ chĩa thẳng về phía sau.',
        ),
      ],
    ),
    'DIAMOND_PUSH_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt hai bàn tay sát dưới giữa ngực sao cho hai ngón cái và ngón trỏ tạo thành hình thoi (hoặc cách 5–10 cm cho cổ tay dễ chịu).',
        'Siết chặt bụng – mông tạo đường thẳng từ gáy đến gót chân.',
      ],
      eccentricDetail: '2.5 giây · Hít vào, hạ thấp ngực chạm nhẹ gần bàn tay với khuỷu khép chếch ra sau.',
      isometricDetail: '0.5 giây · Giữ thân thẳng cứng, ngực cách tay vài cm không để bụng sụp xuống trước.',
      concentricDetail: '1–1.5 giây · Thở ra, đẩy mạnh sàn lên tập trung lực ép từ cơ tam đầu và ngực trong.',
      mindMuscleCue: 'Nếu cổ tay bị đau khi khép sát, hãy tách nhẹ hai tay rộng hơn ~5 cm — hiệu quả vào tay sau vẫn tối đa.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Sụp võng lưng dưới xuống sàn và xòe khuỷu 90° sang ngang.',
          risk: 'Đau mỏi thắt lưng và xoắn căng dây chằng cổ tay – khuỷu tay.',
          fix: 'Siết chặt mông bụng giữ thẳng thân và khép khuỷu góc 30–45° xuôi về hông.',
        ),
      ],
    ),
    'DECLINE_PUSH_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt hai mũi chân vững lên ghế hoặc bục cao (~35–45 cm), chống hai bàn tay xuống sàn rộng hơn vai.',
        'Gồng cứng cơ bụng và mông giữ toàn bộ thân thành một đường dốc thẳng ổn định.',
      ],
      eccentricDetail: '2–2.5 giây · Hít vào, hạ ngực trên tiến về phía khoảng giữa hai bàn tay.',
      isometricDetail: '0.5 giây · Dừng nhẹ khi ngực trên gần chạm sàn, lưng dưới tuyệt đối phẳng.',
      concentricDetail: '1–1.5 giây · Thở ra, đạp sàn đẩy thẳng thân lên siết cơ ngực trên và vai trước.',
      mindMuscleCue: 'Gồng cơ bụng mạnh hơn hít đất thường vì trọng lực ở góc dốc dễ kéo thắt lưng võng xuống.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Để vùng hông và thắt lưng võng chùng xuống thấp khi hạ ngực và xòe khuỷu 90°.',
          risk: 'Chèn ép cột sống thắt lưng và gây áp lực lên mỏm cùng khớp vai.',
          fix: 'Hơi hạ thấp độ cao bục nếu lõi yếu, siết cứng bụng – mông và khép khuỷu ~45°.',
        ),
      ],
    ),
    'PIKE_PUSH_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Bắt đầu từ tư thế chữ V ngược (Downward Dog), nhón nhẹ gót chân đẩy hông lên cao tối đa.',
        'Đặt bàn tay rộng bằng vai, mở rộng các ngón tay bám sàn, dồn trọng tâm lên hai vai.',
      ],
      eccentricDetail: '2.5 giây · Hít vào, khép nhẹ khuỷu ra sau và hạ đỉnh đầu chếch về phía trước hai bàn tay tạo hình tam giác đều.',
      isometricDetail: '0.5 giây · Chạm nhẹ (hoặc cách 2 cm) trán về phía trước đường nối hai bàn tay.',
      concentricDetail: '1–1.5 giây · Thở ra, đẩy mạnh thân chếch lên và lùi lại tư thế chữ V ban đầu.',
      mindMuscleCue: 'Điểm đặt trán và hai bàn tay phải tạo thành 3 đỉnh của một tam giác cân!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hạ trán xuống ngay giữa đường nối hai bàn tay và xòe bè khuỷu sang hai bên.',
          risk: 'Chèn ép cổ vai và mất hoàn toàn góc đòn bẩy vào cơ Delta trước – giữa.',
          fix: 'Chúi vai tiến nhẹ về trước khi hạ xuống để cẳng tay luôn thẳng đứng vuông góc sàn.',
        ),
      ],
    ),
    'ARCHER_PUSH_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Chống hai bàn tay rộng gấp đôi vai (xoay mũi tay hơi chếch ra ngoài 45°), siết bụng mông khóa khung chậu.',
        'Giữ một tay làm tay trụ chính và tay còn lại duỗi thẳng sang ngang làm tay phụ giữ thăng bằng.',
      ],
      eccentricDetail: '2.5 giây · Hít vào, hạ ngực tiến sát về phía bàn tay trụ trong khi cánh tay còn lại duỗi trượt thẳng sang bên.',
      isometricDetail: '0.5 giây · Dừng nhẹ ở đáy với thân người vẫn giữ song song mặt sàn (hông không nghiêng xoay).',
      concentricDetail: '1.5 giây · Thở ra, nhấn mạnh tay trụ đẩy thẳng thân trở về trung tâm (rồi đổi bên).',
      mindMuscleCue: 'Giữ hai hông song song mặt sàn như có thanh thăng bằng trên thắt lưng.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xoay vặn hông lệch hẳn sang một bên và sụp võng thắt lưng xuống thảm.',
          risk: 'Tạo mô-men xoắn lên cột sống thắt lưng và vai trụ khi gánh ~75% trọng lượng.',
          fix: 'Tách hai chân rộng bằng vai để khóa chống xoay hông và gồng chặt bụng suốt pha hạ.',
        ),
      ],
    ),
    'CHIN_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Nắm thanh xà bằng lòng bàn tay hướng về phía mặt, khoảng cách rộng bằng đúng vai.',
        'Siết nhẹ bụng duỗi chân chếch nhẹ về trước (Hollow Body), nhấn bả vai xuống khỏi tai.',
      ],
      eccentricDetail: '2.5–3 giây · Hít vào, hạ thân người xuống từ từ có kiểm soát tới khi hai tay gần duỗi thẳng hoàn toàn.',
      isometricDetail: '0.5 giây · Giữ cằm vượt qua xà với bả vai ép xuống sau (ngực hướng xà).',
      concentricDetail: '1–1.5 giây · Thở ra dứt khoát, kéo hai khuỷu tay hướng xuống hông đưa ngực tiến lên chạm xà.',
      mindMuscleCue: 'Nắm ngửa tay giúp cơ tay trước trợ lực cực tốt — tận dụng để đi ĐỦ BIÊN ĐỘ từ đáy lên đỉnh!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Vung gối đạp chân lấy đà và dừng kéo nửa đường ở ngang trán.',
          risk: 'Lãng phí biên độ co giãn cơ xô/nhị đầu và dễ gây giật căng gân khuỷu tay.',
          fix: 'Khép hai chân giữ thẳng hơi chếch trước và hạ – kéo hết tầm có kiểm soát.',
        ),
      ],
    ),
    'INVERTED_ROW': ExerciseCoachingGuide(
      setupSteps: [
        'Đặt thanh xà ngang tầm hông (~90 cm), nằm ngửa dưới xà nắm thanh rộng hơn vai với gót chân tỳ vững xuống sàn.',
        'Siết chặt cơ mông và bụng nâng cả thân thành một đường thẳng chéo tăm tắp từ vai đến gót chân.',
      ],
      eccentricDetail: '2–2.5 giây · Hít vào, hạ chậm thân xuống tới khi hai cánh tay duỗi thẳng và bả vai mở nhẹ.',
      isometricDetail: '0.5–1 giây · Chạm nhẹ phần ngực dưới sát thanh xà, ép chặt hai xương bả vai vào nhau.',
      concentricDetail: '1–1.5 giây · Thở ra, kéo khuỷu tay hướng về phía sàn đưa ngực tiến sát thanh xà.',
      mindMuscleCue: 'Giữ thân cứng như tấm ván — đừng rướn cổ về phía thanh xà mà hãy kéo ngực lên chạm xà!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hạ võng hông sụp xuống gần sàn và kéo nửa vời rướn cổ thay ngực.',
          risk: 'Mất tác dụng kích thích cơ lưng giữa/trám và gây mỏi cổ.',
          fix: 'Nếu chưa kéo nổi toàn thân thẳng, hãy co gối đặt bàn chân phẳng lên sàn để giảm tải.',
        ),
      ],
    ),
    'MUSCLE_UP': ExerciseCoachingGuide(
      setupSteps: [
        'Treo người trên xà đơn cao với hai tay nắm úp rộng hơn vai một chút, thân gồng nhẹ Hollow Body.',
        'Phát động một nhịp kéo chữ C bùng nổ đưa hông và ngực vòng quanh thanh xà thay vì kéo thẳng đứng đụng xà.',
      ],
      eccentricDetail: '2.5 giây · Hít sâu, hạ chậm qua pha xà kép xuống lại pha treo tay có kiểm soát.',
      isometricDetail: '0.3 giây · Thời khắc chuyển cổ tay (Transition) thật nhanh gập ngực lên phía trên thanh xà.',
      concentricDetail: '1 giây · Kéo bùng nổ đưa ngực trên qua xà rồi đạp mạnh tay sau đẩy thẳng người lên trên xà.',
      mindMuscleCue: 'Kéo thanh xà hướng về BỤNG DƯỚI chứ không kéo thẳng vào cằm — và hai tay phải qua xà CÙNG MỘT LÚC!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Lên lệch một vai trước (Chicken Wing) và vung chân Kipping quá mạnh.',
          risk: 'Nguy cơ rách sụn viền khớp vai (SLAP Tear) và đứt dây chằng vai khi dồn 100% tải lên một bên.',
          fix: 'Luyện thuần thục Chest-to-Bar Pull-up và Straight Bar Dip trước khi chuyển qua Muscle-Up hai tay đồng bộ.',
        ),
      ],
    ),
    'BODYWEIGHT_SQUAT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng hai chân rộng bằng vai, mũi chân xoay nhẹ ra ngoài 15–20°, hai tay thả lỏng.',
        'Gồng nhẹ cơ bụng giữ ngực mở thẳng, đồng thời đưa hai tay ra trước mặt khi hạ người.',
      ],
      eccentricDetail: '2–2.5 giây · Hít sâu, đẩy hông ra sau và gập gối ngồi xuống sâu tối thiểu ngang tầm song song sàn.',
      isometricDetail: '0.5 giây · Giữ hai gót chân dán sát mặt đất, đầu gối mở hướng theo mũi bàn chân.',
      concentricDetail: '1 giây · Thở ra, đạp cả lòng bàn chân đứng thẳng dậy siết nhẹ cơ mông ở đỉnh.',
      mindMuscleCue: 'Phân bổ lực đều lên 3 điểm lòng bàn chân: gót chân, ụ ngón cái và ụ ngón út.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hai gối chụm vào trong (Knee Valgus), nhón gót và gù tròn lưng.',
          risk: 'Gây căng dây chằng chéo khớp gối và hình thành thói quen sai khi chuyển sang tạ nặng.',
          fix: 'Mở gối chủ động sang hai bên và cải thiện độ dẻo cổ chân nếu gót bị nhấc.',
        ),
      ],
    ),
    'PISTOL_SQUAT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng vững trên một chân trụ (mũi chân hướng thẳng), nhấc chân còn lại duỗi thẳng về phía trước song song mặt đất.',
        'Đưa cả hai cánh tay duỗi thẳng ra trước mặt làm đối trọng giữ trọng tâm không ngã về sau.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu, đẩy hông chân trụ ra sau và hạ chậm người xuống sâu nhất có thể (chân duỗi không chạm sàn).',
      isometricDetail: '0.5 giây · Giữ thăng bằng tại điểm đáy với gót chân trụ vẫn dán phẳng dưới sàn.',
      concentricDetail: '1.5 giây · Thở ra mạnh mẽ, đạp dứt khoát qua giữa bàn chân trụ đứng thẳng người lên.',
      mindMuscleCue: 'Khóa thẳng gối và cổ chân của chân đưa về trước để gập hông gọn nhẹ, không va xuống sàn.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gối chân trụ chụm vào trong, nhón gót chân trụ và thả chân duỗi rơi xuống sàn.',
          risk: 'Quá tải dây chằng chéo trước (ACL) và gân bánh chè do toàn bộ trọng lượng dồn lên 1 gối.',
          fix: 'Luyện tập hạ lên ghế/hộp (Box Pistol) trước và hướng gối chân trụ thẳng theo mũi chân.',
        ),
      ],
    ),
    'GLUTE_BRIDGE': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa trên thảm gập hai gối đặt bàn chân rộng bằng hông sao cho khi đẩy hông lên, ống đồng thẳng đứng vuông góc sàn.',
        'Hai cánh tay úp sát thảm hai bên hông, siết nhẹ bụng trước khi đẩy.',
      ],
      eccentricDetail: '2 giây · Hít vào, hạ chậm mông xuống gần chạm nhẹ thảm (hoặc chạm nhẹ rồi lên tiếp).',
      isometricDetail: '1 giây · Giữ tại đỉnh đường thẳng từ Gối – Hông – Vai, siết chặt hai bên mông.',
      concentricDetail: '1 giây · Thở ra, đạp gót chân nâng xương chậu lên cao đồng thời hơi cuộn nhẹ xương cụt lên trên.',
      mindMuscleCue: 'Ngừng đẩy ngay khi Hông – Vai – Gối thành 1 đường thẳng; đẩy cao hơn chỉ là bẻ cong thắt lưng!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Cố đẩy bụng vọt lên cao tạo võng thắt lưng quá mức (Hyperlordosis) ở đỉnh.',
          risk: 'Gây đau thắt lưng sau tập và làm cơ dựng lưng gánh tải thay cơ mông.',
          fix: 'Khóa chặt khung sườn hướng về xương chậu (Ribs Down) và dồn lực siết vào mông.',
        ),
      ],
    ),
    'NORDIC_HAMSTRING_CURL': ExerciseCoachingGuide(
      setupSteps: [
        'Quỳ hai gối trên đệm êm và chèn cố định chắc cổ chân dưới thanh giữ hoặc nhờ bạn tập giữ chặt.',
        'Siết chặt hoàn toàn cơ mông và bụng sao cho từ Đầu gối – Hông – Vai tạo thành một khối thẳng đứng.',
      ],
      eccentricDetail: '3–4 giây · Hít sâu, dùng đùi sau ghìm giữ hãm phanh cho thân người đổ thẳng từ từ xuống thảm (không gập hông).',
      isometricDetail: '0.3 giây · Dùng hai tay chống nhẹ xuống thảm đón thân người ở điểm sát sàn nhất.',
      concentricDetail: '1.5 giây · Thở ra, dùng lực bật nhẹ từ tay kết hợp kéo bằng đùi sau để thu người thẳng về vị trí ban đầu.',
      mindMuscleCue: 'Bí quyết bài Nordic nằm ở PHA HẠ CHẬM — không cho phép gập mông chổng lên trời!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gập gập khớp hông đẩy mông ra sau (Piking) khiến lưng gãy khúc khi hạ người.',
          risk: 'Loại bỏ hoàn toàn sức căng ly tâm tối đa lên bắp đùi sau (mất lợi ích phòng ngừa rách cơ).',
          fix: 'Siết cứng cơ mông hết mức suốt đường đi để giữ hông mở thẳng 180°.',
        ),
      ],
    ),
    'WALL_SIT': ExerciseCoachingGuide(
      setupSteps: [
        'Áp sát toàn bộ lưng từ vai xuống thắt lưng vào mặt tường phẳng, bước hai chân ra trước cách tường ~60 cm.',
        'Trượt lưng xuống đến khi khớp hông và đầu gối đều gập đúng góc 90° (ống đồng thẳng đứng vuông góc sàn).',
      ],
      eccentricDetail: 'Vào thế 2 giây · Hạ từ từ theo mặt tường tới đúng góc vuông 90° rồi ổn định nhịp thở.',
      isometricDetail: 'Giữ tĩnh 30–60 giây · Giữ đều đặn nhịp hít thở sâu bằng bụng, hai gối thẳng hàng mũi chân.',
      concentricDetail: 'Thoát thế 1.5 giây · Thở ra, đạp bàn chân trượt đứng dậy dọc theo tường.',
      mindMuscleCue: 'Không đặt tay chống lên đùi — hãy thả lỏng tay buông thõng hai bên hoặc giơ ngang trước ngực!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ngồi quá cao nửa vời, chụm hai đầu gối vào trong và tỳ tay ấn mạnh lên đùi.',
          risk: 'Giảm áp lực rèn sức bền cơ đùi trước và tạo tải lệch lên sụn bánh chè.',
          fix: 'Canh đùi song song sàn chuẩn 90°, mở nhẹ gối theo mũi chân và thả rời tay khỏi đùi.',
        ),
      ],
    ),
    'SIDE_PLANK': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm nghiêng một bên trên thảm, đặt cẳng tay trụ vuông góc với thân sao cho khuỷu nằm thẳng dưới vai.',
        'Xếp hai bàn chân chồng lên nhau (hoặc đặt chân trên trước chân dưới cho dễ giữ thăng bằng).',
      ],
      eccentricDetail: 'Vào thế · Nâng đẩy hông rời sàn tạo đường thẳng nghiêng từ đầu qua hông tới gót chân.',
      isometricDetail: 'Giữ tĩnh 25–45 giây · Thở đều giữ chặt cơ liên sườn (Obliques) và mông nhỡ bên dưới đẩy hông cao.',
      concentricDetail: 'Hạ thế 1 giây · Hạ nhẹ hông về thảm không thả rơi tự do, rồi đổi bên.',
      mindMuscleCue: 'Tưởng tượng có một dây kéo nâng phần hông sát thảm của bạn hướng thẳng lên trần!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Sụp xệ hông gần chạm thảm và xoay úp vai trên về phía trước.',
          risk: 'Chèn ép bao khớp vai trụ và gây mỏi lệch vùng thắt lưng.',
          fix: 'Đẩy mạnh khuỷu tay xuống sàn để khóa bả vai, mở rộng ngực hướng ngang và nâng cao hông.',
        ),
      ],
    ),
    'HOLLOW_BODY_HOLD': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa trên thảm, nhấn chặt phần thắt lưng xuống sàn (Posterior Pelvic Tilt) sao cho không luồn được bàn tay qua lưng dưới.',
        'Cuộn nâng hai bả vai khỏi thảm, vươn thẳng hai tay qua đầu và duỗi hai chân khép sát nhấc khỏi sàn.',
      ],
      eccentricDetail: 'Điều chỉnh · Nếu thấy thắt lưng bắt đầu nhổm hở khỏi thảm, hãy nâng chân cao lên một chút (~45°).',
      isometricDetail: 'Giữ tĩnh 20–40 giây · Duy trì hít thở ngắn có kiểm soát giữ chặt bụng như sắp chịu một cú đấm.',
      concentricDetail: 'Thu thế · Co gối thu tay từ từ về nghỉ tránh bung bật cột sống.',
      mindMuscleCue: 'Quy tắc vàng: Thắt lưng PHẢI DÍNH CHẶT mặt thảm! Thắt lưng vừa hở lên nghĩa là đã quá sức.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Võng hở thắt lưng khỏi mặt thảm và hạ hai vai nằm bệt xuống sàn.',
          risk: 'Gây căng đau lưng dưới do cơ gập hông Psoas kéo cong cột sống thắt lưng.',
          fix: 'Co nhẹ một gối hoặc nâng góc chân cao hơn (45°) để giữ phần lưng dưới luôn áp chặt thảm.',
        ),
      ],
    ),
    'L_SIT_HOLD': ExerciseCoachingGuide(
      setupSteps: [
        'Nắm chắc hai tay lên xà thấp hoặc chống sát sàn hai bên hông, khóa thẳng cứng khớp khuỷu.',
        'Đẩy mạnh vai xuống thấp rời xa tai (Scapular Depression), gồng bụng – đùi trước.',
      ],
      eccentricDetail: 'Thu thế · Hạ chậm hai chân xuống sàn trước khi chùng khuỷu nghỉ ngơi.',
      isometricDetail: 'Giữ tĩnh 10–30 giây · Siết cứng cơ đùi trước giữ gối thẳng tắp và mũi chân duỗi nhọn tạo chữ L 90°.',
      concentricDetail: 'Vào thế · Nhấn mạnh vai xuống nâng mông ra sau nhẹ và kéo thẳng hai chân lên song song mặt đất.',
      mindMuscleCue: 'Đẩy thân người CAO lên xa mặt sàn bằng cách dìm bả vai xuống hết cỡ — đừng để cổ rụt vào giữa hai vai!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Sụp vai rụt cổ vào giữa hai vai và chùng gối hạ rơi chân xuống dưới phương ngang.',
          risk: 'Căng quá mức cơ thang cổ trên và gãy thế thăng bằng đòn bẩy.',
          fix: 'Nếu chưa duỗi thẳng hai chân nổi, tập biến thể Tuck L-Sit (co gối gọn vào ngực) trước.',
        ),
      ],
    ),
    'SUPERMAN_BACK_EXTENSION': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm sấp hoàn toàn trên thảm, duỗi thẳng hai tay về trước tạo chữ Y nhẹ và hai chân duỗi thẳng sau.',
        'Giữ đầu cổ thẳng hàng tự nhiên, mắt nhìn xuống ngay phía trước thảm.',
      ],
      eccentricDetail: '2 giây · Hít vào, hạ êm ái ngực, tay và chân trở lại chạm nhẹ thảm.',
      isometricDetail: '1–1.5 giây · Giữ tại đỉnh nâng êm vừa phải (~15–20°), siết chặt hai bên mông và cơ dựng lưng.',
      concentricDetail: '1.5 giây · Thở ra, vươn dài tay và mũi chân đồng thời nhấc nhẹ ngực – đùi khỏi mặt thảm.',
      mindMuscleCue: 'Vươn DÀI ra hai đầu trước khi nâng LÊN — không phải uốn gập lưng thật cao như con cá!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Uốn giật quá mức đốt sống thắt lưng (+42°) và ngửa gập cổ lên cao đột ngột.',
          risk: 'Chèn ép diện khớp sau đốt sống thắt lưng (Facet Joint Compression) và đau mỏi cổ.',
          fix: 'Chỉ nâng ngực và đùi cao cách thảm ~10–15 cm vừa đủ cảm nhận cơ mông và lưng dưới siết êm.',
        ),
      ],
    ),
    'AB_WHEEL_ROLLOUT': ExerciseCoachingGuide(
      setupSteps: [
        'Quỳ hai gối trên đệm êm, hai tay nắm chắc trục bánh xe đặt thẳng dưới vai.',
        'Cuộn nhẹ xương chậu (Posterior Pelvic Tilt — như con mèo giận dữ) khóa cứng cơ bụng trước khi lăn.',
      ],
      eccentricDetail: '2.5–3 giây · Hít sâu vào bụng, đẩy hông và tay tiến đồng bộ về trước lăn bánh xe ra xa tới điểm kiểm soát được.',
      isometricDetail: '0.5 giây · Giữ bụng cứng như đá tại điểm duỗi xa nhất — tuyệt đối không để hông sụp xuống.',
      concentricDetail: '1.5 giây · Thở ra, siết mạnh cơ bụng kết hợp nhấn cơ xô kéo bánh xe thu người về.',
      mindMuscleCue: 'Chuyển động xuất phát từ khớp vai và hông CÙNG LÚC — chỉ cần lưng dưới bắt đầu võng là phải dừng ngay!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Mất cuộn xương chậu làm thắt lưng võng sụp mạnh xuống sàn ở điểm duỗi xa nhất.',
          risk: 'Gây chấn thương cấp tính thắt lưng dưới (Lumbar Hyperextension Strain).',
          fix: 'Giới hạn biên độ lăn (tập trước tường chặn) cho đến khi lõi đủ khỏe giữ cuộn hông suốt rep.',
        ),
      ],
    ),
    'DEAD_BUG': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa trên thảm, nâng hai chân co gối 90° ngay trên hông và giơ hai cánh tay thẳng đứng hướng trần.',
        'Nhấn mạnh phần thắt lưng dán sát mặt thảm không chừa bất kỳ khe hở nào.',
      ],
      eccentricDetail: '2.5 giây · Thở ra chậm rãi đồng thời duỗi một chân gần sát sàn và hạ cánh tay phía đối diện qua đầu.',
      isometricDetail: '0.5 giây · Giữ chân cách sàn vài cm mà lưng dưới vẫn hoàn toàn phẳng sát thảm.',
      concentricDetail: '1.5 giây · Hít vào đều đặn, thu tay và chân quay trở về vị trí 90° ban đầu rồi đổi bên.',
      mindMuscleCue: 'Chuyển động tay chân thật CHẬM — thử thách thực sự là giữ thắt lưng bất động trên mặt sàn.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hở cong vồng thắt lưng khỏi mặt thảm (+4–5 cm) khi hạ chân xuống thấp.',
          risk: 'Cơ gập hông cướp hoàn toàn lực của cơ lõi ngang (TVA) và gây mỏi thắt lưng.',
          fix: 'Chỉ hạ chân cao ~30–45° ở những tuần đầu nếu thấy lưng dưới bắt đầu nhấc khỏi thảm.',
        ),
      ],
    ),
    'BIRD_DOG': ExerciseCoachingGuide(
      setupSteps: [
        'Chống tứ chi trên thảm: cổ tay nằm thẳng dưới vai, đầu gối nằm thẳng dưới hông, lưng phẳng tự nhiên.',
        'Gồng nhẹ cơ lõi 360° sao cho có thể đặt một cốc nước thăng bằng trên thắt lưng.',
      ],
      eccentricDetail: '2 giây · Hít vào, thu tay và chân chạm nhẹ hướng vào nhau dưới bụng (hoặc về thảm) giữ lưng êm.',
      isometricDetail: '1 giây · Giữ tĩnh ở đỉnh với tay – lưng – chân tạo đúng một đường thẳng ngang, gót chân đạp thẳng về sau.',
      concentricDetail: '1.5 giây · Thở ra, vươn dài cánh tay phải về trước đồng thời đạp thẳng chân trái ngang tầm hông.',
      mindMuscleCue: 'Hãy nghĩ ĐẠP GÓT CHÂN RA TƯỜNG SAU chứ đừng đá bổng chân lên trần nhà!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đá chân quá cao lên trần khiến lưng dưới bị võng và hông bị lật xoay sang bên.',
          risk: 'Gây chèn ép khớp cột sống thắt lưng và mất giá trị ổn định cột sống.',
          fix: 'Hướng mũi chân xuống mặt sàn và ngừng nâng ngay khi chân song song mặt đất.',
        ),
      ],
    ),
    'RUSSIAN_TWIST': ExerciseCoachingGuide(
      setupSteps: [
        'Ngồi trên thảm gập nhẹ gối, mở ngực giữ lưng phẳng rồi ngả thân người ra sau khoảng 45° cho đến khi cơ bụng căng lên.',
        'Chắp hai tay trước ngực (nhấc nhẹ gót chân nếu lõi đã khỏe, hoặc giữ gót chạm nhẹ sàn để giữ lưng phẳng).',
      ],
      eccentricDetail: 'Xoay liên tục 1.5s/bên · Giữ hông và đầu gối đứng yên tuyệt đối khi xoay thân sang bên kia.',
      isometricDetail: '0.3 giây · Siết nhẹ cơ liên sườn ở biên độ xoay hai bên khi vai quay ~45°.',
      concentricDetail: 'Thở ra đều theo nhịp · Xoay CẢ LỒNG NGỰC VÀ HAI VAI hướng sang trái rồi sang phải.',
      mindMuscleCue: 'Mắt nhìn theo hướng xoay của tay trước ngực — tay chỉ đi theo vai chứ không vung vẩy độc lập!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Cong tròn gù lưng dưới và chỉ vẩy tay sang ngang mà vai không xoay.',
          risk: 'Tạo lực xoắn nén trực tiếp lên đĩa đệm cột sống thắt lưng khi đang ngồi gù.',
          fix: 'Đặt hai gót chân chạm nhẹ sàn để giữ ngực mở thẳng lưng trước khi thêm mức tạ hay tốc độ.',
        ),
      ],
    ),
    'BICYCLE_CRUNCH': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa nhấn chặt thắt lưng xuống thảm, đặt nhẹ các đầu ngón tay sau thái dương (tuyệt đối không đan kéo gáy).',
        'Nâng nhẹ hai bả vai rời thảm và nhấc hai gối gập 90° trên không trung.',
      ],
      eccentricDetail: 'Xoay chậm 1.5s/nhịp · Duỗi thẳng chân còn lại ngang tầm ~30–45° vẫn giữ thắt lưng sát thảm.',
      isometricDetail: '0.3 giây · Dừng nhẹ siết cứng cơ chéo bụng khi phần VAI hướng về phía gối đối diện.',
      concentricDetail: 'Thở ra dứt khoát · Xoay vai phải hướng tới đầu gối trái (không cần khuỷu phải chạm gối).',
      mindMuscleCue: 'Nghĩ \'XOAY NÁCH HƯỚNG VỀ GỐI\' chứ không phải \'kéo cùi chỏ chạm gối\' — tốc độ chậm hiệu quả gấp đôi!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đan tay kéo gập cổ sát ngực và khép hai khuỷu tay vào mặt để chạm gối.',
          risk: 'Gây căng chấn thương cột sống cổ (Cervical Strain) và tập sai nhóm cơ.',
          fix: 'Giữ khoảng cách bằng một nắm tay giữa cằm và ngực, mở rộng khuỷu và xoay từ vai.',
        ),
      ],
    ),
    'DRAGON_FLAG': ExerciseCoachingGuide(
      setupSteps: [
        'Nằm ngửa trên ghế phẳng sao cho hai tay vòng qua đầu nắm chặt hai mép ghế sau gáy, điểm tựa chỉ nằm ở vùng vai trên.',
        'Nâng dựng cả thân người thẳng đứng hướng lên trần như cây nến bằng cách gồng cứng toàn thân.',
      ],
      eccentricDetail: '3–4 giây · Hít sâu, giữ thân người THẲNG ĐƠ TỪ VAI ĐẾN GÓT CHÂN và hạ chậm xuống gần chạm mặt ghế.',
      isometricDetail: '0.3 giây · Giữ thân lơ lửng cách mặt ghế vài cm — hông không chạm đệm, thắt lưng không võng.',
      concentricDetail: '1.5 giây · Thở ra mạnh, gồng toàn bộ bụng – xô – mông kéo thẳng toàn thân dựng đứng trở lại.',
      mindMuscleCue: 'Tuyệt đối không được gập gãy ngang hông! Lưng và chân phải di chuyển như một thanh thép thẳng.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gập gập khớp hông hình chữ V (Piking) hoặc để thắt lưng võng chạm đệm khi hạ.',
          risk: 'Tạo áp lực cực lớn lên cột sống cổ/vai và thắt lưng dưới.',
          fix: 'Tập phiên bản một chân co (Single-Leg Dragon Flag) trước khi giữ hai chân duỗi thẳng hoàn toàn.',
        ),
      ],
    ),
    'BAND_PULL_APART': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng hai chân rộng bằng vai, nắm đoạn dây kháng lực (độ rộng bằng vai) giơ thẳng hai tay ra trước ngang ngực.',
        'Hạ hai vai xuống xa tai và siết chặt cơ bụng chống ưỡn ngực võng lưng.',
      ],
      eccentricDetail: '2 giây · Hít vào, thu hai tay chậm rãi trở về trước ngực vẫn giữ độ căng nhẹ của dây.',
      isometricDetail: '1 giây · Ép chặt hai bả vai vào nhau ở đỉnh động tác khi dây chạm nhẹ ngang xương ức.',
      concentricDetail: '1 giây · Thở ra, kéo tách hai bàn tay thẳng sang ngang cho tới khi dây chạm ngực trên.',
      mindMuscleCue: 'Giữ cổ dài và vai thấp — kéo bằng hai xương bả vai ép vào nhau chứ không bẻ cong thắt lưng!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhún cầu vai cao sát tai và ưỡn ngửa lưng dưới (-10°) khi dây càng lúc càng căng.',
          risk: 'Làm cơ cầu vai trên quá căng cứng (Upper Trap Dominance) thay vì kích hoạt vai sau & lưng giữa.',
          fix: 'Chọn độ dày dây vừa phải để dễ dàng hạ thấp vai và ép sạch hai bả vai phía sau.',
        ),
      ],
    ),
    'BAND_PALLOF_PRESS': ExerciseCoachingGuide(
      setupSteps: [
        'Buộc dây kháng lực ngang tầm ngực, đứng xoay ngang vuông góc với trụ neo và bước xa ra vừa đủ tạo sức căng.',
        'Chùng nhẹ gối hạ trọng tâm thấp, hai tay đan ôm tay cầm đặt ngay giữa xương ức.',
      ],
      eccentricDetail: '2 giây · Hít vào, thu tay từ từ về lại giữa ngực vẫn giữ vai và hông thẳng tăm tắp hướng trước.',
      isometricDetail: '1.5 giây · Giữ thẳng hai cánh tay vươn ra trước ngực chống lại hoàn toàn lực kéo ngang của dây.',
      concentricDetail: '1 giây · Thở ra dứt khoát, đẩy thẳng hai tay ra xa ngay trước đường giữa ngực.',
      mindMuscleCue: 'Đây là bài CHỐNG XOAY (Anti-Rotation) — thắng bại nằm ở việc dây càng muốn kéo xoay người bạn bao nhiêu, bạn càng đứng im bấy nhiêu!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Xoay vặn cột sống và hông nghiêng về phía điểm buộc dây.',
          risk: 'Mất tác dụng khóa ổn định lõi sâu (Obliques & TVA) và gây xoắn lệch cột sống.',
          fix: 'Bước gần trụ neo lại 1 bước cho giảm lực kéo nếu chưa thể giữ vai hông thẳng tuyệt đối.',
        ),
      ],
    ),
    'BURPEE': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng hai chân rộng bằng vai, chuẩn bị nhịp thở đều cho tổ hợp vận động đa khớp liên hoàn.',
        'Ngồi xổm đặt chắc hai bàn tay xuống sàn rộng bằng vai rồi bật gọn hai chân ra sau vào tư thế Plank thẳng.',
      ],
      eccentricDetail: '1 giây · Tiếp đất bằng ụ mũi bàn chân rồi lăn êm về cả bàn chân, chùng nhẹ hông gối hấp thụ lực.',
      isometricDetail: '0.2 giây · Giữ phẳng lưng một nhịp ở tư thế Plank / hít đất chuẩn (không sụp võng thắt lưng).',
      concentricDetail: '1.5 giây · Thu gọn hai chân về sát ngoài bàn tay rồi bật nhảy thẳng lên cao vỗ nhẹ hai tay trên đầu.',
      mindMuscleCue: 'Ưu tiên kỹ thuật Plank sạch ở đáy thay vì lao ầm ầm làm sụp lưng dưới khi thấm mệt!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Sụp võng thắt lưng ở pha Plank dưới đáy và tiếp đất chụm gối cứng khớp.',
          risk: 'Đau thắt lưng cấp tính và chấn thương khớp gối – gân Achilles do lặp lại cường độ cao.',
          fix: 'Có thể thay bật hai chân bằng bước từng chân ra sau (Step-back Burpee) khi nhịp tim quá cao.',
        ),
      ],
    ),
    'MOUNTAIN_CLIMBER': ExerciseCoachingGuide(
      setupSteps: [
        'Vào tư thế High Plank vững vàng: hai cổ tay nằm thẳng dưới vai, các ngón tay xòe bám sàn.',
        'Gồng cứng bụng và mông giữ mông thấp ngang vai thành một đường thẳng dốc ổn định.',
      ],
      eccentricDetail: 'Liên tục · Đạp thẳng chân sau về vị trí Plank khi chân kia chuẩn bị co gối tiến lên.',
      isometricDetail: 'Tức thời · Giữ phần thân trên và mông gần như đứng yên bất động suốt nhịp chuyển chân.',
      concentricDetail: 'Nhanh kiểm soát · Thở ra dứt khoát theo nhịp, kéo luân phiên từng đầu gối tiến sát về phía ngực.',
      mindMuscleCue: 'Vai luôn nằm thẳng trên cổ tay và mông giữ thấp ngang vai — chỉ có đôi chân chạy bên dưới!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhỏng cao mông lên (+20 cm) và trượt lùi vai ra sau cổ tay khi chạy nhanh.',
          risk: 'Biến bài tập lõi tim mạch thành nhảy nhót lưng rời rạc và mỏi cổ tay.',
          fix: 'Chậm lại nhịp chuyển chân (Slow Mountain Climber) để cảm nhận cơ bụng khóa chặt khung chậu.',
        ),
      ],
    ),
    'JUMPING_JACK': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng hai chân khép vừa, tay thả lỏng dọc hông và giữ đầu gối hơi chùng mềm sẵn sàng.',
        'Gồng nhẹ cơ lõi để ổn định cột sống trước khi bật nhảy.',
      ],
      eccentricDetail: '0.4 giây · Khép hai chân thu tay về thân, tiếp đất thật êm trên nửa trước bàn chân với gối hơi chùng.',
      isometricDetail: 'Tức thời · Mở rộng hai chân hơn vai, hai tay vỗ nhẹ trên đầu mà không rụt vai lên tai.',
      concentricDetail: '0.4 giây · Bật nhảy tách nhẹ hai chân sang ngang đồng bộ với vung vòng cung hai tay lên cao.',
      mindMuscleCue: 'Tiếp đất êm không phát tiếng động lớn! Nếu tiếng chân giậm thình thịch là khớp gối đang chịu xóc.',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Tiếp đất khóa cứng khớp gối và để hai gối đổ chụm vào trong.',
          risk: 'Gây đau xương ống đồng (Shin Splints) và quá tải khớp gối khi thực hiện số lần lớn.',
          fix: 'Luôn tiếp đất bằng mũi bàn chân và giữ đầu gối hơi chùng mềm như lò xo.',
        ),
      ],
    ),
    'HIGH_KNEES': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng hông mở nhẹ, gập hai khuỷu tay 90° sát hai bên sườn sẵn sàng đánh tay đồng bộ.',
        'Nâng trọng tâm dồn lên ụ mũi bàn chân, sẵn sàng nhịp chạy tại chỗ.',
      ],
      eccentricDetail: 'Liên tục · Hạ êm bằng mũi bàn chân (gót gần như không chạm nện nặng xuống sàn).',
      isometricDetail: 'Tức thời · Đưa đùi nâng lên ngang tầm hông song song mặt sàn ở mỗi bước.',
      concentricDetail: 'Nhanh dứt khoát · Đánh tay đối xứng nhịp nhàng với động tác kéo mạnh đầu gối hướng lên ngực.',
      mindMuscleCue: 'Thân trên giữ đứng thẳng (không ngửa ra sau) — đánh tay càng gọn nhanh thì chân nâng càng lẹ!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Ngả ngửa lưng ra sau (-16°) và nâng gối thấp nửa vời kèm nện nặng gót chân.',
          risk: 'Tạo xung chấn thẳng lên thắt lưng dưới và khớp cổ chân – ống đồng.',
          fix: 'Giữ thân hơi đổ nhẹ 5° về trước và đáp đất đàn hồi trên phần ụ mũi bàn chân.',
        ),
      ],
    ),
    'JUMP_SQUAT': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng hai chân rộng bằng vai, mở gối tự nhiên theo mũi chân.',
        'Hạ hông ra sau vào tư thế Squat vừa (Quarter-to-Half Squat) đồng thời vung hai tay ra sau tích đà.',
      ],
      eccentricDetail: '1 giây · Chạm mũi bàn chân xuống trước rồi chuyển ngay thành gập hông – gối mềm mại hấp thụ xung lực.',
      isometricDetail: '0.2 giây · Dừng ổn định tư thế Squat cân bằng ở đáy trước khi bắt đầu cú bật tiếp theo.',
      concentricDetail: '0.5 giây · Thở mạnh dứt khoát, duỗi bùng nổ hông – gối – cổ chân vung tay bật thẳng lên không trung.',
      mindMuscleCue: 'Bật nhảy mạnh bao nhiêu thì lúc tiếp đất phải ÊM ÁI như con mèo đáp xuống thảm bấy nhiêu!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Tiếp đất với đầu gối thẳng cứng và hai gối đổ chụm vào trong (Knee Valgus).',
          risk: 'Nguy cơ chấn thương đứt dây chằng chéo trước (ACL) và đau sụn khớp gối cao nhất trong các bài nhảy.',
          fix: 'Luôn mở hai đầu gối sang ngoài khi hạ thấp hông tiếp đất và giữ âm thanh tiếp đất thật nhẹ.',
        ),
      ],
    ),
    'BOX_JUMP': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng cách mép bục gỗ/bục mút khoảng 25–35 cm, chọn chiều cao bục mà bạn có thể tiếp đất với đùi cao ngang hoặc trên song song.',
        'Hạ hông vừa phải tích lực với hai tay vung ra sau, mắt nhìn chắc lên mặt bục.',
      ],
      eccentricDetail: '1.5 giây · Đứng thẳng hết hông trên bục, sau đó BƯỚC TỪNG CHÂN XUỐNG thay vì nhảy ngược xuống.',
      isometricDetail: '0.5 giây · Đứng hẳn hông thẳng trên mặt bục để hoàn tất trọn vẹn rep trước khi xuống.',
      concentricDetail: '0.6 giây · Vung mạnh hai tay lên trên kết hợp duỗi bùng nổ hông nhảy gọn cả hai chân lên giữa mặt bục.',
      mindMuscleCue: 'Không đo thành tích bằng việc co gối thật cao ở trên bục thà rằng bục vừa tầm nhưng tiếp đất VỮNG & ÊM!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Hai gối chụm vào trong và lưng gù tròn đập mạnh bàn chân xuống mặt bục khi tiếp đất.',
          risk: 'Va đập gãy xương ống đồng vào cạnh bục nếu hụt chân hoặc rách dây chằng gối khi tiếp đất lệch.',
          fix: 'Chọn chiều cao bục hợp lý, mở hai gối theo mũi chân khi tiếp đất và luôn bước từng chân xuống.',
        ),
      ],
    ),
    'SKATER_JUMP': ExerciseCoachingGuide(
      setupSteps: [
        'Hạ nhẹ trọng tâm trên một chân (gập nhẹ gối và đẩy hông ra sau), chân kia nhấc nhẹ khỏi sàn.',
        'Chuẩn bị đẩy ngang cơ thể sang bên đối diện như động tác trượt băng tốc độ.',
      ],
      eccentricDetail: '0.8 giây · Tiếp đất êm bằng mũi chân trụ, đẩy hông ra sau hãm đà ngang giữ gối thẳng hàng mũi chân.',
      isometricDetail: '0.4 giây · Giữ thăng bằng ổn định một nhịp ngắn trên chân trụ (chân sau vắt nhẹ phía sau không cần chạm sàn).',
      concentricDetail: '0.6 giây · Đạp mạnh cạnh trong bàn chân trụ bật ngang cơ thể sang bên còn lại.',
      mindMuscleCue: 'Hấp thụ lực tiếp đất bằng CƠ MÔNG đẩy ra sau chứ đừng để gối đổ xoay vào trong!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đầu gối chân trụ sụp chụm vào trong (Valgus Collapse) kèm gù lưng khi hạ người.',
          risk: 'Chấn thương dây chằng chéo trước (ACL) và bong gân cổ chân do lực cắt ngang lớn.',
          fix: 'Thu hẹp cự ly nhảy ngang vừa đủ để có thể giữ thăng bằng êm ái trên một chân trong 0.5 giây.',
        ),
      ],
    ),
    'JUMP_ROPE': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng thẳng giữ khuỷu tay khép gọn cạnh sườn (cẳng tay hơi hướng ra trước ~45°), cầm chắc hai tay cầm dây.',
        'Bắt đầu vung dây bằng chuyển động tròn gọn của hai CỔ TAY, mắt nhìn thẳng phía trước.',
      ],
      eccentricDetail: '0.2 giây · Tiếp đất nhẹ nhàng đàn hồi chỉ trên phần ụ mũi bàn chân (gót không nện xuống đất).',
      isometricDetail: 'Liên tục · Duy trì nhịp thở đều qua mũi/miệng và giữ cột sống thẳng tự nhiên.',
      concentricDetail: '0.2 giây · Bật nhảy thấp đều nhịp vừa đủ cho sợi dây lướt qua dưới gan bàn chân (~2–4 cm).',
      mindMuscleCue: 'Nhảy càng THẤP và xoay cổ tay càng NHỎ thì bạn càng giữ sức bền lâu và bảo vệ bắp chân – khớp gối tốt nhất!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Nhảy quá cao với đầu gối cứng đơ và vung quay rộng cả hai cánh tay.',
          risk: 'Nhanh gây chuột rút bắp chân, đau viêm màng xương ống đồng (Shin Splints) và mỏi vai.',
          fix: 'Chậm nhịp lại, giữ khuỷu tay ép hờ cạnh hông và chỉ bật nhún đàn hồi trên mũi chân.',
        ),
      ],
    ),
    'BATTLE_ROPE_WAVE': ExerciseCoachingGuide(
      setupSteps: [
        'Đứng hạ trọng tâm vào tư thế Quarter Squat vững vàng, đẩy hông nhẹ ra sau giữ lưng phẳng và gồng cứng cơ lõi.',
        'Nắm chắc hai đầu dây thừng đặt hai tay trước hông với chút độ chùng tự nhiên ở sợi dây.',
      ],
      eccentricDetail: 'Liên tục · Đánh luân phiên hai tay lên xuống biên độ ngang ngực – hông để tạo làn sóng đều về cột neo.',
      isometricDetail: 'Liên tục · Giữ thân dưới, lưng và hông đứng vững bất động như bức tượng trong suốt hiệp đánh dây.',
      concentricDetail: 'Nhanh bùng nổ · Dùng lực vai – cánh tay – lõi phát sóng liên tiếp đi hết chiều dài sợi dây.',
      mindMuscleCue: 'Hạ thấp trọng tâm và giữ lưng phẳng — làn sóng chạy trên dây chứ không chạy vào cột sống của bạn!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Gù tròn lưng dưới khi đứng cao gối và nhún cầu vai lên sát tai.',
          risk: 'Gây mỏi thắt lưng cấp tính và căng cơ cổ vai trên khi tập HIIT liên tục.',
          fix: 'Hạ nhẹ mông xuống 10 cm nữa, giữ ngực mở và đánh dây gọn vừa tầm hông tới ngực.',
        ),
      ],
    ),
    'BEAR_CRAWL': ExerciseCoachingGuide(
      setupSteps: [
        'Vào tư thế Quadruped với tay thẳng dưới vai, gối thẳng dưới hông rồi nhấc cả hai đầu gối lên cách mặt sàn chỉ 3–5 cm.',
        'Giữ lưng phẳng như mặt bàn (sẵn sàng đặt một khối gỗ nhỏ trên thắt lưng không bị rơi).',
      ],
      eccentricDetail: 'Liên tục · Đặt nhẹ bàn tay và mũi chân chạm sàn êm ái trước khi đổi nhịp chéo bên kia.',
      isometricDetail: 'Ổn định · Tuyệt đối không để mông nhô cao quá vai hay xoay lắc hông ngang theo bước.',
      concentricDetail: 'Bước chéo 0.6s · Phối hợp nhịp nhàng Tay Phải + Chân Trái tiến bước ngắn (~15–20 cm) cùng một lúc.',
      mindMuscleCue: 'Bước CỰC NGẮN và giữ đầu gối LƯỢN SÁT MẶT ĐẤT 5 cm — đó mới là Bear Crawl đúng chuẩn!',
      badFormDetails: [
        ExerciseBadFormDetail(
          error: 'Đẩy mông vọt cao lên trời (Z cao) và lắc hông mạnh sang hai bên mỗi bước.',
          risk: 'Mất tác dụng rèn cơ lõi chống xoay và dễ gây quá tải dồn lên hai cổ tay.',
          fix: 'Chậm lại nhịp bước, co sát gối gần sàn 5 cm và kiểm soát bước nhỏ đều nhau.',
        ),
      ],
    ),
  };
}
