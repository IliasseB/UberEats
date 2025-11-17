import redis
import random
import json
import math

# --- Constantes pour les moyens de transport ---
VITESSES_MOYENNES = {"Voiture": 45, "Scooter": 35, "Vélo": 15}

# --- Fonctions du restaurants ---

def get_data(redis_conn, key_pattern):
    """Récupère une liste de dictionnaires depuis Redis."""
    keys = redis_conn.keys(key_pattern)
    data_list = []
    for k in keys:
        data = redis_conn.hgetall(k)
        if data: # S'assure qu'il n'est pas vide
            data_list.append(data)
    return data_list

def get_product(redis_conn, resto_id):
    """Trouve un produit aléatoire pour un restaurant."""
    try:
        menus_json = redis_conn.get('menus:data')
        if not menus_json:
            return "Menu Non Trouvé"
        
        menus = json.loads(menus_json)
        # Trouve les plats correspondants au resto
        menu_items = [m for m in menus if m.get('restaurant_id') == resto_id]

        return random.choice(menu_items)['name'] if menu_items else "Menu Non Lié"
    except Exception:
        return "Erreur Menu"

def calculer_temps_livraison(distance_km, preparation_time=15):
    """Estime le temps total de livraison en minutes."""
    speed_kmh = VITESSES_MOYENNES.get("Voiture", 30)
    speed_km_par_minute = speed_kmh / 60
    delivery_time = (distance_km / speed_km_par_minute) + preparation_time + 5 # 5min de marge
    return math.ceil(delivery_time)

def trouver_restaurant_plus_proche(restaurants):
    """
    Simule la recherche du restaurant le plus rapide en parcourant
    tous les restaurants un par un.
    """    
    meilleur_restaurant = None
    temps_min_actuel = float('inf') # On commence avec un temps infini
    distance_finale = 0

    for resto in restaurants:
        # On simule une distance et un temps pour ce resto
        distance = round(random.uniform(2.0, 15.0), 2)
        temps_estime = calculer_temps_livraison(distance)

        #  On compare avec le meilleur temps trouvé jusqu'à présent
        if temps_estime < temps_min_actuel:
            # Si c'est plus rapide, il devient le nouveau meilleur !
            temps_min_actuel = temps_estime
            distance_finale = distance
            meilleur_restaurant = resto
            
    return meilleur_restaurant, distance_finale, temps_min_actuel

def ecouter_notifications(pubsub, order_id, code_confirmation):
    """Boucle d'écoute des messages Pub/Sub pour CETTE commande."""
    
    for message in pubsub.listen():
        # 1. On ignore les messages qui ne sont pas de type 'message'
        if message['type'] == 'message':
            # 2. On décode le message JSON
            try:
                data = json.loads(message['data'])
            except json.JSONDecodeError:
                continue
            
            # 3. On vérifie si le message concerne NOTRE commande
            if data.get('id_commande') != order_id:
                continue
                
            # 4. On réagit au statut
            if data['statut'] == 'Acceptée par le restaurant':
                print(f"\n🔔 Votre commande a été acceptée par le restaurant et est en cours de préparation !")
                print(f"   Votre numéro de commande est le : {order_data['numero_commande']}")
                print(f"   Votre code de confirmation est le : {code_confirmation}")

            elif data['statut'] == 'En cours':
                livreur_details = data['livreur_details']
                print("\n✅ Un livreur a accepté votre course ! Détails :")
                print(f"   Nom : {livreur_details['nom']}")
                print(f"   Moyen de transport : {livreur_details['transport']}")
                print(f"   Numéro de téléphone : {livreur_details['numero_telephone']}")

            elif data['statut'] == 'Terminée':
                print("\n🎉 Votre commande a été livrée avec succès ! Profitez de votre repas et bonne appétit! 🎉")
                break

            elif data['statut'] in ['Refusée', 'Annulée par le livreur']:
                print(f"\n😔 Votre commande a été {data['statut']} et est annulée.")
                R.delete(f"commande:{order_id}")
                break

# --- LOGIQUE PRINCIPALE DU SCRIPT ---
# (S'exécute de haut en bas)

PUB = None
try:
    # 1. Connexion
    R = redis.Redis(decode_responses=True)
    R.ping()
    PUB = R.pubsub()
    PUB.subscribe('notifications_client')
    
    print("👋 Bienvenue sur le simulateur UberEats (Client) 👋")

    # 2. Chargement des données
    print("Chargement des clients et restaurants...")
    clients = get_data(R, 'client:*')
    restaurants = get_data(R, 'restaurant:*')

    if not clients or not restaurants:
        print("❌ Erreur: Clients ou restaurants non trouvés. Vérifiez Redis.")
        exit()
        
    print(f"   {len(clients)} clients et {len(restaurants)} restaurants chargés.\n")

    # 3. Boucle de commande principale
    while True:
        # a. Sélection
        client = random.choice(clients)
        restaurant, distance, temps_estime = trouver_restaurant_plus_proche(restaurants)
        
        print(f"   Meilleur choix : {restaurant['name']} ({temps_estime} min)")
        selected_product = get_product(R, restaurant['restaurant_id'])
        
        if "Menu Non" in selected_product or "Erreur" in selected_product:
             print(f"   ⚠️ Menu non dispo pour {restaurant['name']}. Nouvelle recherche...\n")
             continue # Recommence la boucle

        print(f"   Commande : 1x {selected_product}")

        # b. Création de la commande
        order_id = f"CMD-{random.randint(1000, 9999)}"
        code_confirmation = ''.join(random.choices('0123456789', k=3))

        order_data = {
            "id_commande": order_id,
            "nom_client": f"{client['Prénom']} {client['Nom']}",
            "nom_restaurant": restaurant['name'],
            "id_restaurant": restaurant['restaurant_id'],
            "Produit": selected_product,
            "adresse_livraison": client['Adresse'],
            "adresse_restaurant": restaurant['full_address'],
            "temps_estimee": str(int(temps_estime)),
            "remuneration_livreur": str(round(random.uniform(4.0, 10.0), 2)),
            "code_confirmation": code_confirmation,
            "statut": "En attente d'acceptation"
        }

        # c. Envoi à Redis
        R.hset(f"commande:{order_id}", mapping=order_data)
        R.publish('commandes_client', order_id) 

        print("\n✅ Commande passée ! En attente de confirmation...")
        print("-" * 40)

        # d. Phase d'écoute
        ecouter_notifications(PUB, order_id, code_confirmation)

        # e. Recommencer ?
        print("-" * 40)
        if input("Passer une nouvelle commande ? (oui/non) : ").lower() not in ['oui', 'o']:
            break # Sort de la boucle 'while True'

except redis.exceptions.ConnectionError:
    print(f"❌ ERREUR FATALE: Impossible de se connecter à Redis.")
except KeyboardInterrupt:
    print("\n👋 Simulation interrompue. 👋")
finally:
    if PUB:
        PUB.close() # Ferme la connexion d'écoute
    print("\n✅ Simulation Client terminée.")