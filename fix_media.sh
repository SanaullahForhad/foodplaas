#!/bin/bash

echo "🔧 মিডিয়া ফাইল সমস্যা সমাধান করা হচ্ছে..."

# 1. ডিরেক্টরি তৈরি
mkdir -p media/users/avatars
chmod -R 755 media

# 2. টেস্ট ইমেজ ডাউনলোড
echo "📸 টেস্ট ইমেজ ডাউনলোড করা হচ্ছে..."
curl -s -o media/users/avatars/test.jpg https://via.placeholder.com/300x300?text=Test+Image || \
curl -s -o media/users/avatars/test.jpg https://picsum.photos/300/300

if [ -f "media/users/avatars/test.jpg" ]; then
    echo "✅ টেস্ট ইমেজ ডাউনলোড হয়েছে"
else
    echo "⚠️ ইমেজ ডাউনলোড হয়নি, নিজে একটি ইমেজ কপি করুন"
fi

# 3. URL প্যাটার্ন চেক
echo "🔍 URL প্যাটার্ন চেক করা হচ্ছে..."
python manage.py shell << END
from django.urls import get_resolver
from django.conf import settings

print(f"MEDIA_URL: {settings.MEDIA_URL}")
print(f"MEDIA_ROOT: {settings.MEDIA_ROOT}")
print(f"DEBUG: {settings.DEBUG}")

# URL প্যাটার্ন দেখুন
url_patterns = get_resolver().url_patterns
media_patterns = [p for p in str(url_patterns).split(',') if 'media' in p]
if media_patterns:
    print("✅ Media URL patterns found:", media_patterns)
else:
    print("❌ No media URL patterns found!")
END

echo ""
echo "✅ এখন সার্ভার চালু করুন:"
echo "python manage.py runserver"
echo ""
echo "🔗 টেস্ট URL: http://127.0.0.1:8000/media/users/avatars/test.jpg"
