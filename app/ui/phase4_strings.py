"""English and Arabic text for optional local detection, never identification."""

STRINGS = {
    "phase_four": ("Phase 4 · Face detection", "المرحلة ٤ · كشف الوجوه"),
    "camera_intro": (
        "Preview your webcam and optionally detect faces locally, without identifying anyone.",
        "عاين الكاميرا واكشف الوجوه محلياً عند الرغبة، دون تحديد هوية أي شخص.",
    ),
    "camera_privacy": (
        "Frames stay in memory on this computer. Nothing is saved or uploaded. Optional face "
        "detection uses temporary tracks, not identities. No recognition, enrollment "
        "or attendance.",
        "تبقى الإطارات في ذاكرة هذا الحاسوب. لا تُحفظ ولا تُرفع. يستخدم كشف الوجوه الاختياري "
        "مسارات مؤقتة وليست هويات. لا يوجد تعرف أو تسجيل حيوي أو تسجيل حضور.",
    ),
    "enable_detection": ("Enable face detection", "تفعيل كشف الوجوه"),
    "detection_settings": ("Detection settings", "إعدادات كشف الوجوه"),
    "detection_settings_hint": (
        "Settings last until the app closes. Disable detection to adjust. Size and illumination "
        "are heuristics; quality feedback does not guarantee recognition. Brightness uses 0–255; "
        "sharpness is Laplacian variance at 96 × 96 pixels.",
        "تسري الإعدادات حتى إغلاق التطبيق. أوقف الكشف لتعديلها. الحجم والإضاءة تقديرات؛ "
        "ملاحظات الجودة لا تضمن نجاح التعرف. السطوع من ٠ إلى ٢٥٥؛ الحدة تباين لابلاسيان "
        "عند ٩٦ × ٩٦ بكسل.",
    ),
    "detection_note": (
        "Temporary IDs are not people. Quality is a heuristic, not a recognition guarantee.",
        "المعرّفات المؤقتة لا تمثل أشخاصاً. الجودة تقدير وليست ضماناً لنجاح التعرف.",
    ),
    "detection_off": ("Detection off · 0 faces", "الكشف متوقف · ٠ وجوه"),
    "detection_starting": ("Loading local detector…", "جارٍ تحميل الكاشف المحلي…"),
    "detection_stopping": ("Stopping detection…", "جارٍ إيقاف الكشف…"),
    "detection_waiting": (
        "Detection enabled · waiting for fresh frames",
        "الكشف مفعّل · بانتظار إطارات حديثة",
    ),
    "detection_active": ("Detection active", "الكشف نشط"),
    "detection_summary": (
        "{count} faces · {fps:.1f} detection FPS · {latency:.0f} ms processing",
        "{count} وجوه · {fps:.1f} إطار/ث للكشف · {latency:.0f} مللي ثانية معالجة",
    ),
    "detection_cpu": (
        "App CPU ≈ {cpu:.1f}% of total capacity · sample age {age:.0f} ms",
        "معالج التطبيق ≈ {cpu:.1f}٪ من السعة الكلية · عمر العينة {age:.0f} مللي ثانية",
    ),
    "detection_track": ("Track {id} · {confidence:.0%}", "مسار {id} · {confidence:.0%}"),
    "quality_ok": ("Quality checks passed", "اجتازت فحوص الجودة"),
    "quality_small": ("Move closer", "اقترب من الكاميرا"),
    "quality_dark": ("Low light", "إضاءة ضعيفة"),
    "quality_bright": ("Too bright", "إضاءة مفرطة"),
    "quality_blur": ("Blur / low detail", "ضبابية / تفاصيل قليلة"),
    "quality_unclear": ("Unclear face", "وجه غير واضح"),
    "quality_counts": ("Quality warnings: {details}", "ملاحظات الجودة: {details}"),
    "quality_none": ("No faces in the latest sample", "لا توجد وجوه في أحدث عينة"),
    "detection_model_missing": (
        "Local YuNet model is missing. See the Phase 4 setup guide.",
        "ملف YuNet المحلي مفقود. راجع دليل إعداد المرحلة ٤.",
    ),
    "detection_model_invalid": (
        "Local model failed verification or could not load. Detection stopped.",
        "فشل التحقق من النموذج المحلي أو تحميله. توقف الكشف.",
    ),
    "detection_dependency_missing": (
        "Install the pinned detection dependencies. Camera preview remains available.",
        "ثبّت متطلبات الكشف المحددة. تبقى معاينة الكاميرا متاحة.",
    ),
    "detection_error": (
        "Detection failed and stopped. Disable/re-enable to retry; preview remains available.",
        "فشل الكشف وتوقف. أعد تفعيله للمحاولة؛ تبقى المعاينة متاحة.",
    ),
    "detection_frame_error": ("Frame unavailable for detection.", "الإطار غير متاح للكشف."),
    "detection_confidence": ("Minimum detection confidence", "الحد الأدنى لثقة الكشف"),
    "detection_max_fps": ("Maximum detection FPS", "الحد الأقصى لإطارات الكشف/ث"),
    "detection_input_size": ("Inference longest edge (px)", "أطول ضلع للمعالجة (بكسل)"),
    "detection_min_face_pixels": ("Minimum face side (source px)", "أقل ضلع للوجه (بكسل المصدر)"),
    "detection_min_brightness": ("Minimum brightness (0–255)", "أقل سطوع (٠–٢٥٥)"),
    "detection_max_brightness": ("Maximum brightness (0–255)", "أقصى سطوع (٠–٢٥٥)"),
    "detection_min_sharpness": ("Minimum sharpness variance", "أقل تباين للحدة"),
    "detection_track_timeout": ("Lost track expiry (seconds)", "انتهاء المسار المفقود (ثوانٍ)"),
    "detection_match_iou": ("Track overlap threshold (IoU)", "عتبة تداخل المسارات (IoU)"),
    "about_detail": (
        "Version 0.4.0 · Native Qt Widgets · Phase 4\n"
        "License and distribution notices: docs/DEPENDENCIES_AND_MODELS.md.",
        "الإصدار 0.4.0 · واجهة Qt أصلية · المرحلة ٤\n"
        "إشعارات الترخيص والتوزيع: docs/DEPENDENCIES_AND_MODELS.md.",
    ),
}
