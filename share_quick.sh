#!/bin/bash

echo "🚀 প্রজেক্ট শেয়ার করা শুরু..."

# 1. ডিজে্যাঙ্গো চালু (ব্যাকগ্রাউন্ডে)
python manage.py runserver 0.0.0.0:8080 --insecure &
DJANGO_PID=$!
sleep 3

# 2. লোকাল আইপি বের করার চেষ্টা
IP=$(curl -s ifconfig.me 2>/dev/null || echo "আইপি বের করা যায়নি")

echo ""
echo "==========================================="
echo "✅ সার্ভার চলছে!"
echo "==========================================="
echo "📱 আপনার লোকাল আইপি: http://$(hostname -I 2>/dev/null | awk '{print $1}'):8080"
echo "🌍 পাবলিক আইপি: http://$IP:8080"
echo ""
echo "🚀 লোকালটানেল চালু করুন (২য় টার্মিনালে):"
echo "    lt --port 8080 --subdomain foodplaas-$(date +%s)"
echo ""
echo "🛑 বন্ধ করতে: kill $DJANGO_PID"
echo "==========================================="
