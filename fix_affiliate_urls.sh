#!/bin/bash
echo "Fixing affiliate URLs in templates..."

# admin_dashboard.html
echo "Updating admin_dashboard.html..."
sed -i "s/{% url 'analytics:affiliates' %}/{% url 'affiliates:dashboard' %}/g" templates/users/admin_dashboard.html

# affiliate_dashboard.html - লাইন 8
echo "Updating affiliate_dashboard.html - line 8..."
sed -i "8s|{% url 'affiliates:dashboard' %}|{% url 'affiliates:dashboard' %}|g" templates/users/affiliate_dashboard.html

# affiliate_dashboard.html - লাইন 107
echo "Updating affiliate_dashboard.html - line 107..."
sed -i "107s|{% url 'affiliates:referrals' %}|{% url 'affiliates:referral_list' %}|g" templates/users/affiliate_dashboard.html

# affiliate_dashboard.html - লাইন 110
echo "Updating affiliate_dashboard.html - line 110..."
sed -i "110s|{% url 'affiliates:commissions' %}|{% url 'affiliates:commission_list' %}|g" templates/users/affiliate_dashboard.html

echo "Done!"
