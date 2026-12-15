# Shad Reader — گزارش هوشمند پیام‌های روزانه شاد

ابزاری محلی (Local) برای ورود خودکار به [شاد](https://my.shad.ir/)، خواندن پیام‌های **امروز** (به وقت ایران)، تشخیص پیام‌های مهم با مدل محلی کلمات کلیدی و تحلیل نهایی با هوش مصنوعی از طریق OpenRouter، و تولید یک گزارش HTML زیبا و ریسپانسیو.

---

## ✨ امکانات

- **ورود خودکار به شاد** با شماره تلفن و کد تأیید پیامکی (ذخیره نشست برای اجراهای بعدی)
- **خواندن دقیق پیام‌های امروز** بر اساس منطقه زمانی ایران (`Asia/Tehran`) از ساعت `۰۰:۰۰` تا لحظه اجرا
- **منوی شماره‌دار چت‌ها** برای انتخاب یک چت، چند چت، همه چت‌ها یا جستجو بر اساس نام
- **مدل محلی اهمیت پیام** بر اساس کلمات کلیدی فارسی (`توجه`، `تست`، `آزمون`، `کلاس`، `آنلاین`، `مهلت`، `تحویل` و...)
- **تحلیل هوش مصنوعی** با مدل `meta/muse-ember-1.1:free` از OpenRouter (به همراه fallback خودکار به `openrouter/free`)
- **تشخیص رسانه‌ها** (تصویر، ویدیو، پیام صوتی، فایل) همراه با نام فرستنده و چت
- **گزارش HTML تک‌فایلی، راست‌چین، ریسپانسیو و انیمیشن‌دار** + فایل JSON برای پردازش‌های بعدی
- **ابزار عیب‌یابی `--test-ai`** برای بررسی کلید OpenRouter و اتصال به مدل

---

## 📋 پیش‌نیازها

- **Python 3.10 یا بالاتر**
- اتصال اینترنت (برای شاد و در صورت استفاده، برای OpenRouter)
- حساب OpenRouter (برای بخش تحلیل هوش مصنوعی؛ در صورت عدم تمایل می‌توانید از `--no-ai` استفاده کنید)

---

## 🚀 راه‌اندازی برای دیگران (نصب و اجرا)

git clone <YOUR_REPOSITORY_URL> shad-reader
cd shad-reader

sudo apt update && sudo apt install -y python3 python3-venv python3-pip

python3 -m venv .venv
source .venv/bin/activate

or (windows)
python3 -m venv .venv
source .venv/bin/activate

pip install -U pip
pip install -r requirements.txt

in the terminal : export OPENROUTER_API_KEY="YOUR OPENROUTER API KEY"

optional: python shad_reader.py --test-ai


run : python shad_reader.py
