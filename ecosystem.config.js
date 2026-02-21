module.exports = {
  apps: [{
    name: 'foodplaas',
    script: 'manage.py',
    interpreter: 'python',
    args: 'runserver 0.0.0.0:8000',
    watch: false,
    env: {
      'DJANGO_SETTINGS_MODULE': 'core.settings',
    }
  }]
}
