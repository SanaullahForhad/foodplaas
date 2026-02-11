#!/bin/bash
# Replace 'sales' URLs in all dashboard templates

echo "Fixing admin_dashboard.html..."
sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/admin_dashboard.html

echo "Fixing vendor_dashboard.html..."
sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/vendor_dashboard.html

echo "Fixing affiliate_dashboard.html..."
sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/affiliate_dashboard.html

echo "Fixing customer_dashboard.html..."
sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/customer_dashboard.html

echo "Done! All dashboard URLs fixed."
