import app as myapp
from io import BytesIO

with myapp.app.test_client() as client:
    with open('data/train.csv', 'rb') as f:
        data = dict(file=(f, 'train.csv'))
        response = client.post('/upload', data=data, content_type='multipart/form-data')
        print("Upload Status:", response.status_code)
    
    response = client.get('/employees')
    print("Employees Status:", response.status_code)
    if response.status_code != 200:
        print("Employees Error:", response.data)
        
    response = client.get('/analytics')
    print("Analytics Status:", response.status_code)
    if response.status_code != 200:
        print("Analytics Error:", response.data)
