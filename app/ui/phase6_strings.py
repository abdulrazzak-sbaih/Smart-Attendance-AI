"""English and Arabic text for manual attendance and report pages."""

from app.core.attendance_labels import REPORT_LABELS

STRINGS = {
    "att_on_time": ("Present marks", "سجلات الحضور"),
    "att_day_labels": ("Recent lecture days · DD/MM", "أيام المحاضرات الأخيرة · يوم/شهر"),
    "att_all_students": ("All students", "جميع الطلاب"),
    **{"att_col_" + key: pair for key, pair in REPORT_LABELS.items()},
    "phase_six": ("Phase 6 · Attendance", "المرحلة ٦ · الحضور"),
    "about_detail": (
        "Version 0.6.0 · Local attendance and reports",
        "الإصدار 0.6.0 · الحضور والتقارير المحلية",
    ),
    "records": ("Attendance", "الحضور"),
    "empty_notice": (
        "Open Attendance to manage lecture rosters and review decisions. Refresh for the "
        "latest totals.",
        "افتح صفحة الحضور لإدارة قوائم المحاضرات ومراجعة القرارات. حدّث الصفحة لأحدث الإحصاءات.",
    ),
    "activity_empty": ("No check-ins to display.", "لا توجد تسجيلات حضور لعرضها."),
    "chart_empty": (
        "Open Reports for attendance rates by student and date.",
        "افتح التقارير لعرض نسب الحضور حسب الطالب والتاريخ.",
    ),
    "review_detail": (
        "Review pending entries in Attendance. Closing a session never changes unmarked "
        "entries to absent.",
        "راجع الحالات المعلقة في صفحة الحضور. إغلاق الجلسة لا يحوّل الطلاب دون تسجيل إلى غائبين.",
    ),
    "bio_manual_text": (
        "Verify the student's university ID privately. Use Attendance for manual check-in "
        "or open Enrollments to verify the course roster. No camera or biometric consent is "
        "required.",
        "تحقق من بطاقة الطالب الجامعية على انفراد. استخدم صفحة الحضور للتسجيل اليدوي أو "
        "افتح التسجيل في المقررات لمراجعة القائمة. لا حاجة لكاميرا أو موافقة حيوية.",
    ),
    "camera_privacy": (
        "Live frames stay on this device. No photographs are saved. The camera never writes "
        "attendance.",
        "تبقى الإطارات على هذا الجهاز. لا تُحفظ صور ولا تسجّل الكاميرا الحضور.",
    ),
    "camera_detail": (
        "Preview and detection are optional. Attendance works without a camera.",
        "المعاينة والكشف اختياريان. يمكن تسجيل الحضور بدون كاميرا.",
    ),
    "att_title": ("Lecture attendance", "حضور المحاضرات"),
    "att_intro": (
        "Verify IDs privately. Only an explicit decision can mark a student absent.",
        "تحقق من البطاقات على انفراد. تسجيل الغياب يتطلب قراراً صريحاً.",
    ),
    "att_ready": ("Ready to open", "جاهزة للفتح"),
    "att_open": ("Session open", "الجلسة مفتوحة"),
    "att_closed_label": ("Session closed", "الجلسة مغلقة"),
    "att_open_action": ("Open session", "فتح الجلسة"),
    "att_close_action": ("Close session", "إغلاق الجلسة"),
    "att_close_prompt": (
        "Close this session? New check-ins will stop. Pending reviews and corrections "
        "remain available. No absences will be added.",
        "هل تريد إغلاق الجلسة؟ سيتوقف تسجيل الحضور الجديد وستبقى المراجعات والتصحيحات "
        "متاحة. لن يُسجّل أي غياب.",
    ),
    "att_grace": ("Grace period (min)", "مهلة التأخير بالدقائق"),
    "att_excused_credit": ("Count excused in denominator", "احتساب الأعذار ضمن إجمالي المحاضرات"),
    "att_roster": ("Roster", "قائمة الطلاب"),
    "att_cases": ("Review", "المراجعة"),
    "att_check": ("Check in", "تسجيل الحضور"),
    "att_flag": ("Send for review", "إرسال للمراجعة"),
    "att_correct": ("Correct", "تصحيح"),
    "att_remove": ("Void record", "إلغاء السجل"),
    "att_history": ("History", "السجل السابق"),
    "att_confirm": ("Confirm", "تأكيد"),
    "att_reject": ("Reject", "رفض"),
    "att_resolve": ("Correct & confirm", "تصحيح وتأكيد"),
    "att_review_note": (
        "Verify the student and decision before confirming. Rejection creates no attendance.",
        "تحقق من الطالب والقرار قبل التأكيد. رفض الحالة لا ينشئ سجل حضور.",
    ),
    "att_mark_hint": (
        "Select an enrolled student. Arrival uses the lecture’s local time. Check-in can "
        "calculate lateness automatically.",
        "اختر طالباً مسجلاً. وقت الوصول بالتوقيت المحلي للمحاضرة. يمكن حساب التأخير تلقائياً.",
    ),
    "att_auto": ("Use arrival and grace period", "حسب وقت الوصول ومهلة التأخير"),
    "att_reason": ("Reason", "السبب"),
    "att_reason_hint": (
        "Give a reason for this decision. Avoid medical or biometric details.",
        "اذكر سبب القرار دون تفاصيل طبية أو حيوية.",
    ),
    "att_reason_required": ("Enter a reason of 1–500 characters.", "أدخل سبباً من ١ إلى ٥٠٠ حرف."),
    "att_no_feed": ("Biometric attendance input is disabled.", "استقبال الحضور الحيوي معطّل."),
    "att_closed": (
        "Open a session before checking in students. Closed sessions cannot accept new check-ins.",
        "افتح جلسة لتسجيل الحضور. لا تقبل الجلسات المغلقة تسجيلات جديدة.",
    ),
    "att_already_opened": (
        "This lecture already has a session. Refresh the roster.",
        "توجد جلسة لهذه المحاضرة بالفعل. حدّث القائمة.",
    ),
    "att_invalid_lecture": (
        "Select a scheduled lecture in an active course.",
        "اختر محاضرة مجدولة في مقرر نشط.",
    ),
    "att_locked_lecture": (
        "Attendance history locks this lecture’s schedule and assignment. Close the session "
        "before completing it.",
        "سجل الحضور يمنع تعديل موعد المحاضرة أو تكليفها. أغلق الجلسة قبل إتمامها.",
    ),
    "att_not_enrolled": (
        "This student needs an active course enrollment.",
        "يلزم تسجيل نشط لهذا الطالب في المقرر.",
    ),
    "att_duplicate": (
        "This student already has a record or pending review. Refresh and use Correct or Review.",
        "يوجد سجل أو مراجعة معلقة لهذا الطالب. حدّث القائمة ثم اختر التصحيح أو المراجعة.",
    ),
    "att_stale": (
        "Another decision has been saved. Refresh before continuing.",
        "حُفظ قرار آخر. حدّث القائمة قبل المتابعة.",
    ),
    "att_no_change": ("Change the status or arrival time first.", "غيّر الحالة أو وقت الوصول أولاً."),
    "att_assign": ("Choose an enrolled student and a decision.", "اختر طالباً مسجلاً وقراراً."),
    "att_none": (
        "No eligible lectures. Schedule a lecture first.",
        "لا توجد محاضرات متاحة. جدوِل محاضرة أولاً.",
    ),
    "att_empty_roster": (
        "No students on this roster. Check course enrollments.",
        "لا يوجد طلاب في القائمة. راجع التسجيل في المقررات.",
    ),
    "att_no_reviews": (
        "No review requests for this lecture.",
        "لا توجد طلبات مراجعة لهذه المحاضرة.",
    ),
    "att_version": ("Revision", "التعديل"),
    "att_created": ("Submitted (UTC)", "وقت الإرسال (UTC)"),
    "att_decision": ("Decision", "القرار"),
    "att_proposed": ("Proposed", "المقترح"),
    "att_case": ("Request", "الطلب"),
    "att_unknown": ("Unknown", "غير معروف"),
    "att_uncertain": ("Uncertain", "غير مؤكد"),
    "att_recognized": ("Requires verification", "يتطلب التحقق"),
    "att_confirmed": ("Confirmed", "مؤكد"),
    "att_corrected": ("Corrected", "مصحح"),
    "att_rejected": ("Rejected", "مرفوض"),
    "att_unmarked": ("Unmarked", "دون تسجيل"),
    "att_voided": ("Voided", "ملغى"),
    "att_unassigned": ("Unassigned", "غير محدد"),
    "att_inactive": ("Inactive", "غير نشط"),
    "att_done": ("Saved. The audit log has been updated.", "تم الحفظ وتحديث سجل التدقيق."),
    "att_view": ("Report view", "عرض التقرير"),
    "att_reports": ("Attendance reports", "تقارير الحضور"),
    "att_summary": ("Student summary", "ملخص الطلاب"),
    "att_detail": ("Lecture details", "تفاصيل المحاضرات"),
    "att_summary_hint": (
        "Rate = (Present + Late) ÷ counted decisions. Excused is excluded unless selected "
        "at session opening. Pending and unmarked entries never count.",
        "النسبة = (الحضور + التأخر) ÷ القرارات المحتسبة. تُستبعد الأعذار ما لم تُحدّد عند "
        "فتح الجلسة. لا تُحتسب الحالات المعلقة أو غير المسجلة.",
    ),
    "att_all_courses": ("All courses", "كل المقررات"),
    "att_all_lectures": ("All lectures", "كل المحاضرات"),
    "att_search": ("Student name or ID", "اسم الطالب أو رقمه"),
    "att_report_search": ("Search by student, ID or course", "ابحث باسم الطالب أو رقمه أو المقرر"),
    "att_from": ("From", "من"),
    "att_to": ("To", "إلى"),
    "att_apply": ("Apply filters", "تطبيق التصفية"),
    "att_reset": ("Reset", "إعادة ضبط"),
    "att_page": (
        "{total} rows  ·  Page {page} of {pages}",
        "{total} صفوف  ·  الصفحة {page} من {pages}",
    ),
    "att_sort": (
        "Select a column heading to sort. Exports include all filtered pages.",
        "اضغط على عنوان العمود للترتيب. يشمل التصدير جميع الصفحات المصفّاة.",
    ),
    "att_csv": ("Export CSV", "تصدير CSV"),
    "att_excel": ("Export Excel", "تصدير Excel"),
    "att_exported": ("Exported {count} rows.", "تم تصدير {count} صفوف."),
    "att_dates": (
        "The start date must be on or before the end date.",
        "يجب ألا يتجاوز تاريخ البداية تاريخ النهاية.",
    ),
    "att_file_exists": (
        "Choose a new filename. Existing files are protected.",
        "اختر اسم ملف جديداً. الملفات الموجودة محمية.",
    ),
    "att_export_error": (
        "Export failed. Check the destination, free space and data format.",
        "تعذّر التصدير. تحقق من المسار والمساحة المتاحة وصيغة البيانات.",
    ),
    "att_recent": ("Latest check-ins", "أحدث تسجيلات الحضور"),
    "att_scope": ("All counted decisions", "كل القرارات المحتسبة"),
    "att_total": ("Roster", "القائمة"),
    "att_count": ("Checked in", "سُجّل حضورهم"),
    "att_current": ("Latest session", "أحدث جلسة"),
    "att_local": ("Manual workflow", "تسجيل يدوي"),
    "att_time": ("Local arrival", "الوصول المحلي"),
    "att_remarks": ("Details", "التفاصيل"),
    "att_policy": ("Session rules", "قواعد الجلسة"),
    "att_omit": ("No decision yet", "لم يُتخذ قرار بعد"),
}
