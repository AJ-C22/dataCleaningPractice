import requests
import pandas as pd
import json


BASE_URL = "https://jsonplaceholder.typicode.com/"
session = requests.Session()


posts_url = BASE_URL + "posts"
users_url = BASE_URL + "users"
comments_url = BASE_URL + "comments"


def get_data(url):
   response = session.get(url)
   response.raise_for_status()
   data = response.json()
   return data


post_data = get_data(posts_url)
user_data = get_data(users_url)
comment_data = get_data(comments_url)


parsed_users = []
df = pd.DataFrame(user_data)
df = df[["id", "username", "email"]]

posts = pd.DataFrame(post_data)
posts = posts[["userId", "id"]].rename(columns={"id":"postId"})

df = posts.merge(df, right_on="id", left_on="userId")
df = df.groupby(["userId", "id", "username", "email"])["postId"].count()
#print(df)

#Challenge 2
user_df = {}
for user in user_data:
    userId = user.get("id")
    id_url = posts_url + "?userId=" + str(userId)
    r = session.get(url=id_url)
    data = r.json()
    num_posts = len(data)
    if userId not in user_df:
        user_df[userId] = []
    user_df[userId].append(num_posts)

    comment_total = 0
    for post in data:
        postId = post.get("id")
        id_url = comments_url + "?postId=" + str(postId)
        r = session.get(url=id_url)
        data = r.json()
        comment_total += len(data)

    user_df[userId].append(comment_total)

df_2 = pd.DataFrame(user_df).T.reset_index().rename(columns={0:"posts", 1:"comments"})



print(df_2)
