import requests


url = "http://10.0.0.112:30901/ideas-ap-service/api/v2/ideas/file_V2/download"
headers = {"Content-Type": "application/json", 'scenarioId': '34183'}

params = {'filePath': '/files/aps/2025/12/23/result/1766473581767.zip', 'fileName': 'test.zip'}

res = requests.post(url, headers=headers, params=params)

print(res)       