# Flask (Python) Backend - app.py

import utils.http_session
import utils.transport
import utils.session
from flask import Flask, jsonify, request
from firebase_admin import credentials, firestore, initialize_app
import firebase_admin
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

app = Flask(__name__)

# Initialize Firebase Admin SDK
cred = credentials.Certificate("mysmartbite-firebase-adminsdk-fbsvc-b0ad77e797.json")  # Replace with your path
firebase_admin.initialize_app(cred)
db = firestore.client()

def get_user_likes(user_id):
    """Retrieves the liked product IDs for a given user."""
    try:
        likes_ref = db.collection('likes').where('userId', '==', user_id).stream()
        liked_product_ids = [like.to_dict().get('productId') for like in likes_ref if like.to_dict().get('productId')]
        return liked_product_ids
    except Exception as e:
        print(f"Error getting user likes: {e}")
        return []

print("user likes")    
print(get_user_likes("0nmv875FUZSPs0rhmYntiBiDwCF2"))

def get_product_features(product_ids):
    """Retrieves product features from Firestore."""
    product_features = {}
    for product_id in product_ids:
        try:
            product_doc = db.collection('products').document(product_id).get()
            if product_doc.exists:
                product_data = product_doc.to_dict()
                print(product_data)
                # Extract relevant features (adjust based on your data)
                features = [product_data.get('category_id', 0), product_data.get('price', 0), product_data.get('rating', 0), product_data.get('feature1',0), product_data.get('feature2',0)] #example
                product_features[product_id] = features
        except Exception as e:
            print(f"Error getting product features: {e}")

    return product_features

def recommend_products(user_id):
    """Recommends products based on user likes."""
    liked_product_ids = get_user_likes(user_id)
    if not liked_product_ids:
        return []

    product_features = get_product_features(liked_product_ids)
    if not product_features:
        return []

    # Calculate average user preference vector
    user_preference_vector = np.mean(list(product_features.values()), axis=0)

    # Get all products and their features for recommendation
    all_products_ref = db.collection('products').stream()
    all_product_data = {doc.id: doc.to_dict() for doc in all_products_ref}
    all_product_features = get_product_features(list(all_product_data.keys()))

    # Calculate cosine similarity
    similarity_scores = {}
    for product_id, features in all_product_features.items():
        if product_id not in liked_product_ids: #don't recommend liked products
            similarity = cosine_similarity([user_preference_vector], [features])[0][0]
            similarity_scores[product_id] = similarity

    # Sort products by similarity
    recommended_product_ids = sorted(similarity_scores, key=similarity_scores.get, reverse=True)[:10] #top 10 recommendations
    recommended_products = [all_product_data.get(product_id) for product_id in recommended_product_ids]

    return recommended_products


print("recc")
print(recommend_products("0nmv875FUZSPs0rhmYntiBiDwCF2"))
@app.route('/recommendations/<user_id>', methods=['GET'])
def get_recommendations(user_id):
    """API endpoint to get product recommendations."""
    recommendations = recommend_products(user_id)
    return jsonify(recommendations)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)