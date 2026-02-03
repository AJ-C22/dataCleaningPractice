import requests
import json
import pandas as pd
import numpy as np
import concurrent.futures

session = requests.Session()

base_url = 'https://pokeapi.co/api/v2/pokemon?'

def main_request(base_url):
    buffer = []
    count = 0
    total = 0

    while True:
        params = {"limit":100, "offset":count}
        r = session.get(url=base_url, params=params)
        data = r.json()

        if not data["results"]:
            break

        total += len(data["results"])
        count += params["limit"]

        buffer.extend(data["results"])
    
    return buffer

data = main_request(base_url)


def parse_json(response):
    parsed = []
    for i, entry in enumerate(response):
        url = entry["url"]
        r = session.get(url=url)
        data = r.json()
        poke_id = data.get("id")
        name = entry.get("name")
        print(i, name)
        print()
        abilities = data.get("abilities")
        height = data.get("height")
        weight = data.get("weight")
        base_exp = data.get("base_experience")

        parsed_abilities = []
        for ability in abilities:
            ability = ability["ability"]
            ability_name = ability.get("name")
            parsed_abilities.append(ability_name)

        parsed.append({
            "id": poke_id,
            "name": name,
            "height": height,
            "weight": weight,
            "base_exp": base_exp,
            "abilties": parsed_abilities
        })
    return parsed 

def get_urls(data):
    urls = []
    for entry in data:
        urls.append(entry["url"])
    return urls

urls = get_urls(data)

def parsed_json_optimized(urls):


    def json_work(url):
        r = session.get(url=url, timeout=2)
        data = r.json()
        poke_id = data.get("id")
        name = data.get("name")
        print(name)
        print()

        abilities = data.get("abilities")
        height = data.get("height")
        weight = data.get("weight")
        base_exp = data.get("base_experience")

        parsed_abilities = []
        for ability in abilities:
            ability = ability["ability"]
            ability_name = ability.get("name")
            parsed_abilities.append(ability_name)

        return {
            "id": poke_id,
            "name": name,
            "height": height,
            "weight": weight,
            "base_exp": base_exp,
            "abilities": parsed_abilities
        }

    parsed = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        results = executor.map(json_work, urls)

    for r in results:
        if r is not None:
            parsed.append(r)

    return parsed

parsed_data = parsed_json_optimized(urls)
df = pd.DataFrame(parsed_data)
df["height_group"] = np.select([(df["height"]<=7), (df["height"]<= 15 )& (df["height"] > 7), (df["height"] > 15)], ["small","medium","big"],default="unknown")

print(df.head(10))
print()
aggregated_weight = df.groupby("height_group").agg({"weight":"mean", "height":"mean"})
print(aggregated_weight.head(10))


