import 'package:material_ui/material_ui.dart';

@immutable
class BodySystemSymptom {
  const BodySystemSymptom({
    required this.key,
    required this.nameAr,
    required this.nameEn,
  });

  final String key;
  final String nameAr;
  final String nameEn;

  String localizedName({required bool isArabic}) => isArabic ? nameAr : nameEn;
}

@immutable
class BodySystemCategory {
  const BodySystemCategory({
    required this.id,
    required this.nameAr,
    required this.nameEn,
    required this.icon,
    required this.symptoms,
  });

  final String id;
  final String nameAr;
  final String nameEn;
  final IconData icon;
  final List<BodySystemSymptom> symptoms;

  String localizedName({required bool isArabic}) => isArabic ? nameAr : nameEn;
}

/// Complete bilingual catalog of clinical body systems with visual organ icons,
/// mapped directly to the backend's 141 canonical symptom features.
abstract final class BodySystemsCatalog {
  static const List<BodySystemCategory> systems = <BodySystemCategory>[
    BodySystemCategory(
      id: 'cardiac',
      nameAr: 'القلب والأوعية',
      nameEn: 'Heart & Vascular',
      icon: Icons.favorite_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'chest_pain', nameAr: 'ألم وضغط بالصدر', nameEn: 'Chest Pain'),
        BodySystemSymptom(key: 'palpitations', nameAr: 'خفقان وتسارع ضربات القلب', nameEn: 'Palpitations'),
        BodySystemSymptom(key: 'breathlessness', nameAr: 'ضيق وصعوبة في التنفس', nameEn: 'Shortness of Breath'),
        BodySystemSymptom(key: 'sweating', nameAr: 'تعرق غزير مفاجئ', nameEn: 'Profuse Sweating'),
        BodySystemSymptom(key: 'dizziness', nameAr: 'دوخة ودوار وعدم اتزان', nameEn: 'Dizziness'),
        BodySystemSymptom(key: 'swollen_legs', nameAr: 'تورم الساقين والقدمين', nameEn: 'Swollen Legs'),
      ],
    ),
    BodySystemCategory(
      id: 'respiratory',
      nameAr: 'الجهاز التنفسي والصدر',
      nameEn: 'Lungs & Chest',
      icon: Icons.air_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'cough', nameAr: 'سعال وكحة مستمرة', nameEn: 'Persistent Cough'),
        BodySystemSymptom(key: 'phlegm', nameAr: 'بلغم مع السعال', nameEn: 'Phlegm'),
        BodySystemSymptom(key: 'breathlessness', nameAr: 'ضيق وصعوبة في التنفس', nameEn: 'Shortness of Breath'),
        BodySystemSymptom(key: 'chest_pain', nameAr: 'ألم وضغط بالصدر', nameEn: 'Chest Pain'),
        BodySystemSymptom(key: 'blood_in_sputum', nameAr: 'خروج دم مع البلغم', nameEn: 'Blood in Sputum'),
        BodySystemSymptom(key: 'mucoid_sputum', nameAr: 'بلغم لزج ومخاطي', nameEn: 'Mucoid Sputum'),
        BodySystemSymptom(key: 'rusty_sputum', nameAr: 'بلغم صدئ وبني اللون', nameEn: 'Rusty Sputum'),
      ],
    ),
    BodySystemCategory(
      id: 'digestive',
      nameAr: 'المعدة والبطن',
      nameEn: 'Stomach & Digestive',
      icon: Icons.local_dining_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'acidity', nameAr: 'حموضة وحرقان فم المعدة', nameEn: 'Acidity & Heartburn'),
        BodySystemSymptom(key: 'stomach_pain', nameAr: 'ألم وتقلصات في المعدة', nameEn: 'Stomach Pain'),
        BodySystemSymptom(key: 'abdominal_pain', nameAr: 'ألم في البطن', nameEn: 'Abdominal Pain'),
        BodySystemSymptom(key: 'abdominal_cramps', nameAr: 'تقلصات ومغص بالبطن', nameEn: 'Abdominal Cramps'),
        BodySystemSymptom(key: 'vomiting', nameAr: 'قيء وترجيع', nameEn: 'Vomiting'),
        BodySystemSymptom(key: 'nausea', nameAr: 'غثيان ورغبة في التقيؤ', nameEn: 'Nausea'),
        BodySystemSymptom(key: 'indigestion', nameAr: 'عسر هضم وشعور بالامتلاء', nameEn: 'Indigestion'),
        BodySystemSymptom(key: 'bloating', nameAr: 'انتفاخ وغازات بالبطن', nameEn: 'Bloating'),
        BodySystemSymptom(key: 'passage_of_gases', nameAr: 'كثرة خروج الغازات والريح', nameEn: 'Gas Passage'),
        BodySystemSymptom(key: 'constipation', nameAr: 'إمساك وصعوبة الإخراج', nameEn: 'Constipation'),
        BodySystemSymptom(key: 'diarrhoea', nameAr: 'إسهال متكرر', nameEn: 'Diarrhea'),
        BodySystemSymptom(key: 'bloody_stool', nameAr: 'دم مع البراز', nameEn: 'Bloody Stool'),
        BodySystemSymptom(key: 'pain_during_bowel_movements', nameAr: 'ألم أثناء التبرز', nameEn: 'Pain During Bowel Movements'),
        BodySystemSymptom(key: 'pain_in_anal_region', nameAr: 'ألم في الشرج (بواسير)', nameEn: 'Anal Region Pain'),
        BodySystemSymptom(key: 'irritation_in_anus', nameAr: 'حكة وحرقان بالشرج', nameEn: 'Anal Irritation'),
        BodySystemSymptom(key: 'distention_of_abdomen', nameAr: 'بروز وانتفاخ البطن', nameEn: 'Abdominal Distension'),
        BodySystemSymptom(key: 'stomach_bleeding', nameAr: 'نزيف معوي أو ترجيع بني', nameEn: 'GI Bleeding'),
        BodySystemSymptom(key: 'yellowing_of_eyes', nameAr: 'اصفرار بياض العين (يرقان)', nameEn: 'Yellowing of Eyes'),
        BodySystemSymptom(key: 'yellowish_skin', nameAr: 'اصفرار وشحوب الجلد', nameEn: 'Yellowish Skin'),
      ],
    ),
    BodySystemCategory(
      id: 'neuro',
      nameAr: 'المخ والأعصاب',
      nameEn: 'Brain & Nerves',
      icon: Icons.psychology_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'headache', nameAr: 'صداع وألم بالرأس', nameEn: 'Headache'),
        BodySystemSymptom(key: 'dizziness', nameAr: 'دوخة ودوار وعدم اتزان', nameEn: 'Dizziness'),
        BodySystemSymptom(key: 'spinning_movements', nameAr: 'دوار حركي والشعور بلف الغرفة', nameEn: 'Vertigo'),
        BodySystemSymptom(key: 'unsteadiness', nameAr: 'ترنح وصعوبة الحفاظ على التوازن', nameEn: 'Unsteadiness'),
        BodySystemSymptom(key: 'loss_of_balance', nameAr: 'فقدان التوازن والسقوط', nameEn: 'Loss of Balance'),
        BodySystemSymptom(key: 'weakness_of_one_body_side', nameAr: 'ضعف أو شلل في نصف الجسم', nameEn: 'Unilateral Weakness'),
        BodySystemSymptom(key: 'slurred_speech', nameAr: 'ثقل وصعوبة في نطق الكلام', nameEn: 'Slurred Speech'),
        BodySystemSymptom(key: 'altered_sensorium', nameAr: 'تشوش الوعي والارتباك', nameEn: 'Altered Consciousness'),
        BodySystemSymptom(key: 'lack_of_concentration', nameAr: 'تشتت وصعوبة في التركيز', nameEn: 'Lack of Concentration'),
        BodySystemSymptom(key: 'visual_disturbances', nameAr: 'اضطرابات بصرية وزغللة', nameEn: 'Visual Disturbances'),
        BodySystemSymptom(key: 'blurred_and_distorted_vision', nameAr: 'تشوش وازدواجية الرؤية', nameEn: 'Blurred Vision'),
        BodySystemSymptom(key: 'anxiety', nameAr: 'قلق وتوتر عصبي وخوف', nameEn: 'Anxiety'),
        BodySystemSymptom(key: 'restlessness', nameAr: 'تململ وقلق حركي', nameEn: 'Restlessness'),
      ],
    ),
    BodySystemCategory(
      id: 'ortho',
      nameAr: 'العظام والمفاصل',
      nameEn: 'Bones & Joints',
      icon: Icons.accessibility_new_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'joint_pain', nameAr: 'ألم وتيبس بالمفاصل', nameEn: 'Joint Pain'),
        BodySystemSymptom(key: 'joint_redness', nameAr: 'احمرار وسخونة حول المفصل', nameEn: 'Joint Redness'),
        BodySystemSymptom(key: 'swelling_joints', nameAr: 'تورم وانتفاخ المفاصل', nameEn: 'Swollen Joints'),
        BodySystemSymptom(key: 'knee_pain', nameAr: 'ألم وخشونة بالركبة', nameEn: 'Knee Pain'),
        BodySystemSymptom(key: 'back_pain', nameAr: 'ألم أسفل الظهر', nameEn: 'Lower Back Pain'),
        BodySystemSymptom(key: 'neck_pain', nameAr: 'ألم وتيبس بالرقبة', nameEn: 'Neck Pain'),
        BodySystemSymptom(key: 'stiff_neck', nameAr: 'تصلب الرقبة وصعوبة ثنيها', nameEn: 'Stiff Neck'),
        BodySystemSymptom(key: 'hip_joint_pain', nameAr: 'ألم في مفصل الفخذ والحوض', nameEn: 'Hip Joint Pain'),
        BodySystemSymptom(key: 'movement_stiffness', nameAr: 'صعوبة وتيبس في الحركة صباحاً', nameEn: 'Morning Stiffness'),
        BodySystemSymptom(key: 'painful_walking', nameAr: 'ألم وصعوبة أثناء المشي', nameEn: 'Painful Walking'),
        BodySystemSymptom(key: 'muscle_pain', nameAr: 'ألم ووجع في العضلات', nameEn: 'Muscle Aches'),
        BodySystemSymptom(key: 'cramps', nameAr: 'تشنجات وتقلصات عضلية', nameEn: 'Muscle Cramps'),
        BodySystemSymptom(key: 'weakness_in_limbs', nameAr: 'ضعف ووهن في الأطراف', nameEn: 'Weakness in Limbs'),
      ],
    ),
    BodySystemCategory(
      id: 'ent',
      nameAr: 'الأنف والأذن والحلق',
      nameEn: 'ENT & Throat',
      icon: Icons.hearing_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'sore_throat', nameAr: 'ألم والتهاب شديد بالحلق', nameEn: 'Sore Throat'),
        BodySystemSymptom(key: 'throat_irritation', nameAr: 'احتقان وحكة بالحلق', nameEn: 'Throat Irritation'),
        BodySystemSymptom(key: 'patches_in_throat', nameAr: 'صديد وبقع بيضاء على اللوزتين', nameEn: 'Patches on Tonsils'),
        BodySystemSymptom(key: 'difficulty_swallowing', nameAr: 'صعوبة وألم عند البلع', nameEn: 'Difficulty Swallowing'),
        BodySystemSymptom(key: 'ear_pain', nameAr: 'ألم شديد في الأذن', nameEn: 'Ear Pain'),
        BodySystemSymptom(key: 'runny_nose', nameAr: 'رشح وسيلان بالأنف', nameEn: 'Runny Nose'),
        BodySystemSymptom(key: 'congestion', nameAr: 'انسداد واحتقان الأنف', nameEn: 'Nasal Congestion'),
        BodySystemSymptom(key: 'continuous_sneezing', nameAr: 'عطس مستمر ومتكرر', nameEn: 'Continuous Sneezing'),
        BodySystemSymptom(key: 'sinus_pressure', nameAr: 'ضغط وألم الجيوب الأنفية بالجبهة', nameEn: 'Sinus Pressure'),
        BodySystemSymptom(key: 'loss_of_smell', nameAr: 'فقدان حاسة الشم', nameEn: 'Loss of Smell'),
      ],
    ),
    BodySystemCategory(
      id: 'derm',
      nameAr: 'الجلدية والطفح',
      nameEn: 'Skin & Allergy',
      icon: Icons.healing_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'skin_rash', nameAr: 'طفح جلدي واحمرار', nameEn: 'Skin Rash'),
        BodySystemSymptom(key: 'itching', nameAr: 'حكة وهرش جلدي', nameEn: 'Itching'),
        BodySystemSymptom(key: 'nodal_skin_eruptions', nameAr: 'حبوب ونتوءات عقدية', nameEn: 'Skin Eruptions'),
        BodySystemSymptom(key: 'pus_filled_pimples', nameAr: 'بثور وحبوب صديدية', nameEn: 'Pus Pimples'),
        BodySystemSymptom(key: 'blackheads', nameAr: 'رؤوس سوداء بالبشرة', nameEn: 'Blackheads'),
        BodySystemSymptom(key: 'blister', nameAr: 'فقاعات مائية بالجلد', nameEn: 'Blisters'),
        BodySystemSymptom(key: 'skin_peeling', nameAr: 'تقشر وتساقط قشور الجلد', nameEn: 'Skin Peeling'),
        BodySystemSymptom(key: 'silver_like_dusting', nameAr: 'قشور فضية متراكمة (صدفية)', nameEn: 'Silver Scales'),
        BodySystemSymptom(key: 'yellow_crust_ooze', nameAr: 'قشور صفراء عسلية (حصف)', nameEn: 'Yellow Crusts'),
        BodySystemSymptom(key: 'red_spots_over_body', nameAr: 'بقع حمراء منتشرة بالجسم', nameEn: 'Red Spots'),
        BodySystemSymptom(key: 'bruising', nameAr: 'كدمات دموية زرقاء بالجلد', nameEn: 'Skin Bruising'),
      ],
    ),
    BodySystemCategory(
      id: 'urinary',
      nameAr: 'الكلى والمسالك',
      nameEn: 'Kidney & Urinary',
      icon: Icons.water_drop_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'burning_micturition', nameAr: 'حرقان وألم أثناء التبول', nameEn: 'Burning Urination'),
        BodySystemSymptom(key: 'bladder_discomfort', nameAr: 'انزعاج وضغط في المثانة', nameEn: 'Bladder Discomfort'),
        BodySystemSymptom(key: 'continuous_feel_of_urine', nameAr: 'شعور مستمر بالحاجة للتبول', nameEn: 'Continuous Urge'),
        BodySystemSymptom(key: 'polyuria', nameAr: 'كثرة التبول والتبول المتكرر', nameEn: 'Frequent Urination'),
        BodySystemSymptom(key: 'flank_pain', nameAr: 'مغص كلوي وألم حاد بالجنب والظهر', nameEn: 'Renal Colic (Flank Pain)'),
        BodySystemSymptom(key: 'dark_urine', nameAr: 'بول داكن مائل للون الشاي', nameEn: 'Dark Urine'),
        BodySystemSymptom(key: 'yellow_urine', nameAr: 'بول أصفر فاقع', nameEn: 'Deep Yellow Urine'),
        BodySystemSymptom(key: 'foul_smell_of_urine', nameAr: 'رائحة كريهة للبول', nameEn: 'Foul-Smelling Urine'),
        BodySystemSymptom(key: 'spotting_urination', nameAr: 'تنقيط في البول وصعوبة تدفق', nameEn: 'Spotting Urination'),
      ],
    ),
    BodySystemCategory(
      id: 'general',
      nameAr: 'حمى وأعراض عامة',
      nameEn: 'Fever & General',
      icon: Icons.thermostat_rounded,
      symptoms: <BodySystemSymptom>[
        BodySystemSymptom(key: 'high_fever', nameAr: 'حمى وسخونية عالية (> 38.5)', nameEn: 'High Fever'),
        BodySystemSymptom(key: 'mild_fever', nameAr: 'سخونية وحمى خفيفة', nameEn: 'Mild Fever'),
        BodySystemSymptom(key: 'chills', nameAr: 'قشعريرة ورعشة بالجسم', nameEn: 'Chills'),
        BodySystemSymptom(key: 'shivering', nameAr: 'رجفة واهتزاز من البرد', nameEn: 'Shivering'),
        BodySystemSymptom(key: 'sweating', nameAr: 'تعرق غزير مفاجئ', nameEn: 'Profuse Sweating'),
        BodySystemSymptom(key: 'fatigue', nameAr: 'تعب وإرهاق عام بالجسم', nameEn: 'Fatigue'),
        BodySystemSymptom(key: 'malaise', nameAr: 'وعكة صحية وتكسير في الجسم', nameEn: 'General Malaise'),
        BodySystemSymptom(key: 'lethargy', nameAr: 'خمول ونعاس مستمر', nameEn: 'Lethargy'),
        BodySystemSymptom(key: 'pale_skin', nameAr: 'شحوب واصفرار الوجه (أنيميا)', nameEn: 'Pale Skin'),
        BodySystemSymptom(key: 'weight_loss', nameAr: 'فقدان ونقصان سريع في الوزن', nameEn: 'Weight Loss'),
        BodySystemSymptom(key: 'weight_gain', nameAr: 'زيادة غير مبررة في الوزن', nameEn: 'Weight Gain'),
        BodySystemSymptom(key: 'loss_of_appetite', nameAr: 'فقدان تام للشهية', nameEn: 'Loss of Appetite'),
        BodySystemSymptom(key: 'excessive_hunger', nameAr: 'جوع شديد ومستمر', nameEn: 'Excessive Hunger'),
        BodySystemSymptom(key: 'swelled_lymph_nodes', nameAr: 'تورم الغدد اللمفاوية بالرقبة', nameEn: 'Swollen Lymph Nodes'),
        BodySystemSymptom(key: 'eye_redness', nameAr: 'احمرار والتهاب العينين', nameEn: 'Eye Redness'),
      ],
    ),
  ];

  static BodySystemCategory systemById(String id) {
    return systems.firstWhere(
      (sys) => sys.id == id,
      orElse: () => systems.first,
    );
  }

  static BodySystemSymptom? findSymptomByKey(String key) {
    for (final system in systems) {
      for (final symptom in system.symptoms) {
        if (symptom.key == key) return symptom;
      }
    }
    return null;
  }
}
