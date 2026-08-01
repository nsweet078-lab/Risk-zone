# ============================================
# الملف الرابع: run.py (تشغيل المشروع)
# ============================================
import subprocess
import sys
import os

print("🚀 تشغيل مشروع المناطق الآمنة في السودان")
print("📁 التأكد من وجود الملفات المطلوبة...")

# التأكد من وجود ملف البيانات
if not os.path.exists('sudan_conflict_data_final.csv'):
    print("❌ ملف 'sudan_conflict_data_final.csv' غير موجود!")
    print("📌 يرجى وضع ملف البيانات في نفس المجلد.")
    sys.exit(1)

# التأكد من وجود الملفات الثلاثة
required_files = ['main.py', 'data_page.py', 'algorithms_page.py']
missing = [f for f in required_files if not os.path.exists(f)]

if missing:
    print(f"❌ الملفات التالية غير موجودة: {', '.join(missing)}")
    print("📌 تأكد من وجود جميع الملفات الثلاثة.")
    sys.exit(1)

print("✅ جميع الملفات موجودة")
print("🌐 تشغيل الخادم...")
subprocess.run(["python", "main.py"])
