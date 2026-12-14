"""Camera preview translations; no recognition or recording features."""

STRINGS = {
    "live": ("Camera preview", "معاينة الكاميرا"),
    "phase_three": ("Phase 3 · Local camera", "المرحلة ٣ · الكاميرا المحلية"),
    "camera_intro": (
        "Check your laptop or USB webcam before future attendance setup.",
        "اختبر كاميرا الحاسوب أو كاميرا USB قبل إعداد الحضور مستقبلاً.",
    ),
    "camera_privacy": (
        "Local live preview only. Images are not saved or uploaded. No face detection, "
        "recognition, biometric enrollment or attendance recording. The camera stops "
        "when you leave this page, change language, sign out or close the window.",
        "معاينة مباشرة محلية فقط. لا تُحفظ الصور ولا تُرفع. لا يوجد كشف وجوه أو تعرف "
        "أو تسجيل حيوي أو تسجيل حضور. تتوقف الكاميرا عند مغادرة الصفحة أو تغيير اللغة "
        "أو تسجيل الخروج أو إغلاق النافذة.",
    ),
    "select_camera": ("Camera", "الكاميرا"),
    "camera_resolution": ("Resolution", "الدقة"),
    "camera_fps": ("Camera FPS profile", "معدل إطارات الكاميرا"),
    "camera_fps_value": ("Up to {fps:g} FPS", "حتى {fps:g} إطار/ث"),
    "camera_settings_hint": (
        "Only device-advertised formats are offered. The driver chooses the rate within "
        "each profile; measured delivery may vary. Stop before changing settings.",
        "تظهر الصيغ التي يعلنها الجهاز فقط. يحدد برنامج التشغيل المعدل ضمن كل صيغة "
        "وقد يختلف المعدل الفعلي. أوقف الكاميرا قبل تغيير الإعدادات.",
    ),
    "start_camera": ("Start camera", "تشغيل الكاميرا"),
    "stop_camera": ("Stop camera", "إيقاف الكاميرا"),
    "refresh_cameras": ("Refresh cameras", "تحديث الكاميرات"),
    "camera_default": ("System default", "الافتراضية للنظام"),
    "camera_builtin": ("Likely built-in", "مدمجة على الأرجح"),
    "camera_none": ("No cameras found", "لم يُعثر على كاميرات"),
    "camera_no_formats": ("No supported formats reported", "لم يعلن الجهاز صيغاً مدعومة"),
    "camera_stopped": ("● Camera off", "● الكاميرا متوقفة"),
    "camera_opening": ("● Starting camera…", "● جارٍ تشغيل الكاميرا…"),
    "camera_active": ("● CAMERA ACTIVE · Local preview", "● الكاميرا نشطة · معاينة محلية"),
    "camera_stopping": ("● Releasing camera…", "● جارٍ تحرير الكاميرا…"),
    "camera_error": ("● Camera unavailable", "● الكاميرا غير متاحة"),
    "camera_preview_empty": (
        "Your live preview appears here after Start camera.",
        "تظهر المعاينة المباشرة هنا بعد تشغيل الكاميرا.",
    ),
    "camera_metrics": (
        "{width} × {height} · {fps:.1f} FPS received",
        "\u2066{width} × {height}\u2069 · \u2066{fps:.1f}\u2069 إطار/ث مستلم",
    ),
    "camera_metrics_empty": (
        "No live frames · Camera off",
        "لا توجد إطارات مباشرة · الكاميرا متوقفة",
    ),
    "camera_busy": (
        "This camera is already in use by another application instance.",
        "تستخدم نسخة أخرى من التطبيق هذه الكاميرا.",
    ),
    "camera_unavailable": (
        "Cannot open the camera. Close other camera apps, check the privacy shutter and "
        "Windows Settings → Privacy & security → Camera, then refresh and try again.",
        "تعذر فتح الكاميرا. أغلق تطبيقات الكاميرا الأخرى وتحقق من غطاء الخصوصية "
        "وإعدادات Windows ← الخصوصية والأمان ← الكاميرا، ثم حدّث وحاول مجدداً.",
    ),
    "camera_unsupported": (
        "The camera rejected this format. Choose another resolution/FPS profile.",
        "رفضت الكاميرا هذه الصيغة. اختر دقة أو معدل إطارات آخر.",
    ),
    "camera_disconnected": (
        "Camera disconnected. Reconnect it, refresh, and press Start camera.",
        "انقطع اتصال الكاميرا. أعد توصيلها وحدّث ثم اضغط تشغيل الكاميرا.",
    ),
    "camera_stalled": (
        "Frames stopped arriving. The camera was released; refresh and retry.",
        "توقف وصول الإطارات. حُررت الكاميرا؛ حدّث وحاول مجدداً.",
    ),
    "camera_open_timeout": (
        "No frames arrived. Check camera access, then try another format.",
        "لم تصل إطارات. تحقق من صلاحيات الكاميرا ثم جرّب صيغة أخرى.",
    ),
    "camera_frame_error": (
        "The camera frame could not be displayed. Try another format.",
        "تعذر عرض إطار الكاميرا. جرّب صيغة أخرى.",
    ),
    "camera_discovery_error": (
        "Camera discovery failed. Check device access and refresh.",
        "فشل اكتشاف الكاميرات. تحقق من الوصول للأجهزة وحدّث.",
    ),
    "camera_backend_error": (
        "Camera support could not initialize. Check the Qt Multimedia installation.",
        "تعذر تهيئة الكاميرا. تحقق من تثبيت Qt Multimedia.",
    ),
    "camera_title": ("Local camera preview", "معاينة الكاميرا المحلية"),
    "camera_detail": (
        "Open Camera preview to start your webcam. No attendance is recorded.",
        "افتح معاينة الكاميرا لتشغيلها. لا يُسجّل الحضور.",
    ),
    "camera_available": ("AVAILABLE IN CAMERA PREVIEW", "متاحة في معاينة الكاميرا"),
    "about_detail": (
        "Version 0.3.0 · Native Qt Widgets · Phase 3\n"
        "License and distribution notices: docs/DEPENDENCIES_AND_MODELS.md.",
        "الإصدار 0.3.0 · واجهة Qt أصلية · المرحلة ٣\n"
        "إشعارات الترخيص والتوزيع: docs/DEPENDENCIES_AND_MODELS.md.",
    ),
}
