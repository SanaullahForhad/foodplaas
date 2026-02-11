#!/bin/bash
# Foodplaas Deployment Script

echo "Starting Foodplaas deployment..."

# Update system packages
sudo apt update
sudo apt upgrade -y

# Install required packages
sudo apt install -y python3-pip python3-venv nginx postgresql postgresql-contrib

# Create PostgreSQL database and user
sudo -u postgres psql << EOF
CREATE DATABASE foodplaas_db;
CREATE USER foodplaas_user WITH PASSWORD '${DB_PASSWORD}';
ALTER ROLE foodplaas_user SET client_encoding TO 'utf8';
ALTER ROLE foodplaas_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE foodplaas_user SET timezone TO 'Asia/Kuwait';
GRANT ALL PRIVILEGES ON DATABASE foodplaas_db TO foodplaas_user;
\q
EOF

# Create project directory
sudo mkdir -p /var/www/foodplaas
sudo chown $USER:$USER /var/www/foodplaas

# Copy project files
cp -r . /var/www/foodplaas/
cd /var/www/foodplaas

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Configure environment variables
cat > .env << EOF
DEBUG=False
SECRET_KEY=${SECRET_KEY}
ALLOWED_HOSTS=foodplaas.com,www.foodplaas.com,localhost
DB_NAME=foodplaas_db
DB_USER=foodplaas_user
DB_PASSWORD=${DB_PASSWORD}
DB_HOST=localhost
DB_PORT=5432
TIME_ZONE=Asia/Kuwait
EOF

# Run migrations
python manage.py migrate
python manage.py collectstatic --noinput

# Create superuser (uncomment if needed)
# python manage.py createsuperuser

# Configure Gunicorn
cat > gunicorn.service << EOF
[Unit]
Description=Foodplaas Gunicorn Service
After=network.target

[Service]
User=$USER
Group=www-data
WorkingDirectory=/var/www/foodplaas
Environment="PATH=/var/www/foodplaas/venv/bin"
ExecStart=/var/www/foodplaas/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/var/www/foodplaas/foodplaas.sock \
    core.wsgi:application

[Install]
WantedBy=multi-user.target
EOF

sudo cp gunicorn.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start gunicorn
sudo systemctl enable gunicorn

# Configure Nginx
cat > foodplaas << EOF
server {
    listen 80;
    server_name foodplaas.com www.foodplaas.com;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        root /var/www/foodplaas;
    }
    
    location /media/ {
        root /var/www/foodplaas;
    }
    
    location / {
        include proxy_params;
        proxy_pass http://unix:/var/www/foodplaas/foodplaas.sock;
    }
}
EOF

sudo cp foodplaas /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/foodplaas /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

echo "Deployment completed successfully!"
echo "Access your site at: http://foodplaas.com"
