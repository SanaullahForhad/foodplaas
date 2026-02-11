#!/bin/bash
echo "=== Checking all dashboard files for 'sales' URL ==="

# admin_dashboard.html
echo "1. Checking admin_dashboard.html..."
if grep -q "{% url.*sales.*%}" templates/users/admin_dashboard.html; then
    echo "   Found 'sales' URL. Replacing..."
    sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/admin_dashboard.html
    sed -i "s/{% url \"sales\" %}/{% url \"users:analytics_dashboard\" %}/g" templates/users/admin_dashboard.html
else
    echo "   No 'sales' URL found."
fi

# vendor_dashboard.html
echo "2. Checking vendor_dashboard.html..."
if grep -q "{% url.*sales.*%}" templates/users/vendor_dashboard.html; then
    echo "   Found 'sales' URL. Replacing..."
    sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/vendor_dashboard.html
    sed -i "s/{% url \"sales\" %}/{% url \"users:analytics_dashboard\" %}/g" templates/users/vendor_dashboard.html
else
    echo "   No 'sales' URL found."
fi

# affiliate_dashboard.html
echo "3. Checking affiliate_dashboard.html..."
if grep -q "{% url.*sales.*%}" templates/users/affiliate_dashboard.html; then
    echo "   Found 'sales' URL. Replacing..."
    sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/affiliate_dashboard.html
    sed -i "s/{% url \"sales\" %}/{% url \"users:analytics_dashboard\" %}/g" templates/users/affiliate_dashboard.html
else
    echo "   No 'sales' URL found."
fi

# customer_dashboard.html
echo "4. Checking customer_dashboard.html..."
if grep -q "{% url.*sales.*%}" templates/users/customer_dashboard.html; then
    echo "   Found 'sales' URL. Replacing..."
    sed -i "s/{% url 'sales' %}/{% url 'users:analytics_dashboard' %}/g" templates/users/customer_dashboard.html
    sed -i "s/{% url \"sales\" %}/{% url \"users:analytics_dashboard\" %}/g" templates/users/customer_dashboard.html
else
    echo "   No 'sales' URL found."
fi

echo "=== Done! ==="
