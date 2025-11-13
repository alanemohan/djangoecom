import os
import sys
import django
# ensure project root (d:\testing) is on sys.path so Django settings can be imported
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'test1.settings')
django.setup()
from django.test import Client
from django.contrib.auth import get_user_model
User = get_user_model()

# cleanup any previous test user
User.objects.filter(username='testuser_auto').delete()

c = Client()
resp = c.post('/accounts/register/', {
    'username': 'testuser_auto',
    'email': 'testauto@example.com',
    'password1': 'Abcd1234!',
    'password2': 'Abcd1234!'
}, follow=True, HTTP_HOST='127.0.0.1')

print('HTTP status:', resp.status_code)
print('Redirect chain:', resp.redirect_chain)

content = resp.content.decode('utf-8')
print("'Account created' alert present:", 'Account created successfully' in content)

# show first 4000 chars to inspect form rendering/errors
print('\n--- Response snippet (first 4000 chars) ---\n')
print(content[:4000])

print('\nUser exists in DB:', User.objects.filter(username='testuser_auto').exists())
