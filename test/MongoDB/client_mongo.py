import json
import random
import math
import pymongo
import os
import time

# --- Configuration de la connexion MongoDB ---
URI = "mongodb+srv://iliassedevelop_db_user:Ib11052004@cluster0.fpu59ol.mongodb.net/"
CLIENT = pymongo.MongoClient(URI)
DB = CLIENT["UberEars"]

# Vitesse moyenne des livreurs en km/h
VITESSES_MOYENNES = {
    "Voiture": 45,
    "Scooter": 35,
    "Vélo": 15
}

def get_db_collections():
    try:
        collections = {
            "clients": list(DB["Client"].find({})),
            "restaurants": list(DB["Restaurant"].find({})),
            "menus": list(DB["Menu"].find({}))
        }
        if any(not collections[key] for key in collections):
            print("❌ Erreur : Les collections Client, Restaurant ou Menu sont vides.")
            return None
        return collections
    except Exception as e:
        print(f"❌ Erreur lors de la récupération des données de MongoDB : {e}")
        return None

def calculer_temps_livraison(distance_km, transport_type="Voiture", avg_preparation_time=15):
    speed_kmh = VITESSES_MOYENNES.get(transport_type, 30)
    speed_km_par_minute = speed_kmh / 60
    delivery_time_min = (distance_km / speed_km_par_minute) + avg_preparation_time + 5
    return math.ceil(delivery_time_min)

def trouver_restaurant_plus_proche(client, restaurants):
    meilleur_restaurant = None
    distance_min = float('inf')
    temps_min = float('inf')

    for resto in restaurants:
        distance = round(random.uniform(2.0, 15.0), 2)
        temps_estime = calculer_temps_livraison(distance, "Voiture")
        
        if temps_estime < temps_min:
            temps_min = temps_estime
            distance_min = distance
            meilleur_restaurant = resto
            
    return meilleur_restaurant, distance_min, temps_min

def passer_commande():
    collections = get_db_collections()
    if not collections:
        CLIENT.close()
        return

    while True:
        client = random.choice(collections["clients"])
        restaurant, distance, temps_estime = trouver_restaurant_plus_proche(client, collections["restaurants"])
        
        if restaurant is None:
            print("\n😔 Aucun restaurant disponible. Impossible de passer la commande.")
            break
        
        # Sélection aléatoire d'un produit du menu
        restaurant_menu = [item for item in collections['menus'] if item['restaurant_id'] == restaurant['restaurant_id']]
        if restaurant_menu:
            selected_product = random.choice(restaurant_menu)['name']
        else:
            selected_product = "Produit Aléatoire"
        

        numero_commande_complet = ''.join(random.choices('0123456789', k=6))
        code_confirmation = numero_commande_complet[-3:]

        # Ajout de l'input pour le message du client
        message_client = input("\n📝 Souhaitez-vous laisser un message au restaurant ? : ")
        
        order = {
            "id_commande": f"CMD-{random.randint(1000, 9999)}",
            "nom_restaurant": restaurant['name'],
            "id_restaurant": restaurant['restaurant_id'],
            "nom_client": f"{client['Prénom']} {client['Nom']}",
            "id_livreur": None,
            "Produit": selected_product,
            "numero_commande": numero_commande_complet,
            "adresse_livraison": client['Adresse'],
            "adresse_restaurant": restaurant['full_address'],
            "temps_estimee": int(temps_estime),
            "cout_commande": round(random.uniform(10.0, 50.0), 2),
            "remuneration_livreur": round(random.uniform(4.0, 10.0), 2),
            "distance": distance,
            "code_confirmation": code_confirmation,
            "statut_commande": "En attente d'acceptation",
            "message_client": message_client
        }
        
        try:
            result = DB["Commandes"].insert_one(order)
            print("✅ Commande passée avec succès !")
            print(f"   Commande ID : {order['id_commande']}")
            print(f"   Restaurant : {order['nom_restaurant']}")
            print("   En attente d'une confirmation du restaurant...")
            
            # Utilisation de Change Streams pour un suivi en temps réel
            with DB["Commandes"].watch([
                {"$match": {"documentKey._id": result.inserted_id}}
            ], full_document='updateLookup') as stream:
                for change in stream:
                    commande_status = change['fullDocument'].get('statut_commande')
                    if commande_status == "Acceptée par le restaurant":
                        print(f"\n🔔 Votre commande a été acceptée par le restaurant et est en cours de préparation !")
                        print(f"   Votre numéro de commande est le : {order['numero_commande']}")
                        print(f"   Votre code de confirmation est le : {code_confirmation}")
                    elif commande_status == "Refusée":
                        print(f"\n😔 Votre commande {order['id_commande']} a été refusée par le restaurant.")
                        DB["Commandes"].delete_one({"_id": change['fullDocument']['_id']})
                        break
                    elif commande_status == "En cours":
                        livreur_details = change['fullDocument'].get('livreur_details')
                        print("\n✅ Un livreur a accepté votre course ! Détails :")
                        print(f"   Nom : {livreur_details['nom']}")
                        print(f"   Moyen de transport : {livreur_details['transport']}")
                        print(f"   Numéro de téléphone : {livreur_details['numero_telephone']}")
                    elif commande_status == "Terminée":
                        print("\n🎉 Votre commande a été livrée avec succès ! Profitez de votre repas et bonne appétit! 🎉")
                        break
                    elif commande_status == "Annulée par le livreur":
                        print("\n😔 Votre commande a été annulée par le livreur. Veuillez réessayer.")
                        break
            
            recommencer = input("\nSouhaitez-vous passer une nouvelle commande ? (oui/non) : ").lower()
            if recommencer != 'oui':
                break
            
        except Exception as e:
            print(f"❌ Erreur lors de l'insertion de la commande ou de l'écoute du stream : {e}")
            break

if __name__ == "__main__":
    passer_commande()
    CLIENT.close()
    print("\n✅ Simulation Client terminée. Connexion fermée.")