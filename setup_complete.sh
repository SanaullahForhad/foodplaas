#!/bin/bash

echo "🚀 Foodplaas সম্পূর্ণ সেটআপ শুরু..."

# 1. ALLOWED_HOSTS আপডেট
echo "📝 ALLOWED_HOSTS আপডেট করা হচ্ছে..."
sed -i "s/ALLOWED_HOSTS = .*/ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0', '*']/" core/settings.py

# 2. মাইগ্রেশন
echo "🔄 মাইগ্রেশন করা হচ্ছে..."
python manage.py migrate

# 3. স্ট্যাটিক ফাইল
echo "🎨 স্ট্যাটিক ফাইল কালেক্ট করা হচ্ছে..."
python manage.py collectstatic --noinput

# 4. লোকাল আইপি বের করা
IP=$(ip addr show | grep inet | grep -v 127.0.0.1 | head -1 | awk '{print $2}' | cut -d/ -f1)
echo "🌐 আপনার লোকাল IP: $IP"

# 5. ngrok সেটআপ (যদি থাকে)
if command -v ngrok &> /dev/null; then
    echo "🔗 ngrok URL তৈরি করা হচ্ছে (Ctrl+C দিয়ে বন্ধ করুন)..."
    ngrok http 8000 &
    sleep 3
fi

# 6. সার্ভার চালু
echo "✅ সার্ভার চালু হচ্ছে: http://$IP:8000"
echo "Press Ctrl+C to stop"
python manage.py runserver 0.0.0.0:8000 --insecure
