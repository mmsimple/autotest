import requests


url = "http://10.0.0.229:30986/ideas-ap-service/api/v2/ideas/mrp/calc"
headers = {"Content-Type": "application/json", 'scenarioId': '34183'}
json_data = {
    "saleDemandSelectorExpression": {
        "sortExpressions": [
            {
                "sortExpression": "deliveryDate",
                "sortType": "asc"
            }
        ]
    },
    "inventorySelectorExpression": {
        "sortExpressions": [
            {
                "sortExpression": "supplyType",
                "sortType": "asc",
                "valueMapping": {
                    "inventory": 1,
                    "arrival_plan": 2
                }
            }
        ]
    }
}

res = requests.post(url, headers=headers, json=json_data)

print(res.json())