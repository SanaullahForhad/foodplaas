import os
import re

def fix_sales_urls_in_file(file_path):
    """Replace sales URLs with analytics_dashboard in a file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Replace all variations of sales URL
        patterns = [
            r"{%\s*url\s*['\"]sales['\"]\s*%}",
            r"{%\s*url\s*['\"]users:sales['\"]\s*%}",
            r"{%\s*url\s*['\"]admin:sales['\"]\s*%}",
            r"href=\"{%\s*url\s*['\"]sales['\"]\s*%}\"",
        ]
        
        for pattern in patterns:
            content = re.sub(pattern, "{% url 'users:analytics_dashboard' %}", content)
        
        # Write back if changed
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return True
    except Exception as e:
        print(f"Error fixing {file_path}: {e}")
        return False

# Fix all dashboard templates
templates_dir = "templates/users"
dashboard_files = [
    "admin_dashboard.html",
    "vendor_dashboard.html", 
    "affiliate_dashboard.html",
    "customer_dashboard.html"
]

for file_name in dashboard_files:
    file_path = os.path.join(templates_dir, file_name)
    if os.path.exists(file_path):
        print(f"Fixing {file_path}...")
        if fix_sales_urls_in_file(file_path):
            print(f"  ✓ {file_name} fixed")
        else:
            print(f"  ✗ Failed to fix {file_name}")
    else:
        print(f"  ! {file_name} not found")

print("\nAll dashboard templates have been fixed!")
