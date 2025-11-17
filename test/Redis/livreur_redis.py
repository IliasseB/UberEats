import redis
import time
import sys
import select
import json
import math

# --- Connexion Redis ---
R = redis.Redis(decode_responses=True)
PUB = R.pubsub()
PUB.subscribe('annonces_livreur')

# Vitesse moyenne des livreurs (pour le calcul du temps estimé)
VITESSES_MOYENNES = {"Voiture": 45, "Scooter": 35, "Vélo": 15}

def calculer_temps_livraison(distance_km, transport_type, avg_preparation_time=15):
    speed_kmh = VITESSES_MOYENNES.get(transport_type, 30)
    speed_km_par_minute = speed_kmh / 60
    delivery_time_min = (distance_km / speed_km_par_minute) + avg_preparation_time + 5
    return math.ceil(delivery_time_min)

def get_livreur_disponible():
    # Chercher le premier livreur disponible
    for key in R.keys('livreur:*'):
        if R.hget(key, 'etat') == 'Disponible':
            return key, R.hgetall(key)
    return None, None


def chercher_courses_livreur():
    print("--- 🛵 Terminal du Livreur 🛵 ---")
    print("En attente d'annonces de livraison...")

    for message in PUB.listen():
        if message['type'] == 'message' and message['channel'] == 'annonces_livreur':
            order_id = message['data']
            livreur_key, livreur = get_livreur_disponible()

            if livreur:
                commande = R.hgetall(f"commande:{order_id}")
                distance = float(commande['distance'])
                temps_estime = calculer_temps_livraison(distance, livreur['transport'])

                print(f"\n🔔 Nouvelle course disponible pour vous, {livreur['Prénom']} !")
                print("=" * 50)
                print(f"   Restaurant : {commande['nom_restaurant']}")
                print(f"   Adresse client : {commande['adresse_livraison']}")
                print(f"   Distance : {distance} km")
                print(f"   ⏱️ Temps estimé : {temps_estime} minutes")
                print(f"   💰 Rémunération : {commande['remuneration_livreur']} $")
                print("=" * 50)
                
                decision = input("Voulez-vous accepter cette course ? (oui/non) : ").lower()

                if decision == 'oui':
                    remuneration_float = float(commande['remuneration_livreur'])

                    # 1. Mise à jour de l'état du Livreur
                    R.hset(livreur_key, "etat", "En cours de livraison")
                    
                    livreur_details = {'nom': livreur['Prénom'], 'transport': livreur['transport'], 'numero_telephone': livreur['numero_telephone']}
                    
                    # 2. Mise à jour du Hash Commande
                    R.hmset(f"commande:{order_id}", {
                        "statut": "En cours",
                        "id_livreur": livreur.get('id_livreur'),
                        "livreur_details": json.dumps(livreur_details)
                    })
                    
                    # 3. Notifie le client que le livreur a accepté
                    R.publish('notifications_client', json.dumps({'id_commande': order_id, 'statut': 'En cours', 'livreur_details': livreur_details}))

                    print(f"✅ Course acceptée. Votre état est maintenant 'En cours de livraison'.")
                    
                    input("Appuyez sur Entrée une fois arrivé chez le client...")
                    
                    start_time = time.time()
                    code_entree = ""
                    timeout = 60
                    while time.time() - start_time < timeout:
                        sys.stdout.write(f"\rVeuillez entrer le code de confirmation (il vous reste {timeout - int(time.time() - start_time)}s) : ")
                        sys.stdout.flush()
                        if sys.stdin in select.select([sys.stdin], [], [], 0.1)[0]:
                            code_entree = sys.stdin.readline().strip()
                            break
                        time.sleep(0.1)
                    
                    # Nettoyer la ligne
                    sys.stdout.write('\r' + ' ' * 100 + '\r')
                    sys.stdout.flush()

                    if not code_entree or time.time() - start_time >= 60:
                        print("\n❌ Délai de 1 minute dépassé. La course est annulée.")
                        R.hset(livreur_key, "etat", "Disponible")
                        R.hset(f"commande:{order_id}", "statut", "Annulée par le livreur")
                        R.publish('notifications_client', json.dumps({'id_commande': order_id, 'statut': 'Annulée par le livreur'}))
                    elif code_entree == commande['code_confirmation']:
                        print("\n✅ Code de confirmation correct. Livraison terminée.")
                        
                        # Incrémenter le solde du livreur
                        R.hincrbyfloat(livreur_key, 'solde', remuneration_float)
                        
                        R.hset(livreur_key, "etat", "Disponible")
                        R.hset(f"commande:{order_id}", "statut", "Terminée")
                        R.publish('notifications_client', json.dumps({'id_commande': order_id, 'statut': 'Terminée'}))
                        
                        print(f"Vous avez gagné {remuneration_float:.2f} $.")
                    else:
                        print("\n❌ Code de confirmation incorrect. Votre état reste 'En cours de livraison'.")
                else:
                    print("❌ Course refusée. Recherche d'autres annonces...")
        
if __name__ == '__main__':
    try:
        chercher_courses_livreur()
    except KeyboardInterrupt:
        pass
    finally:
        print("\n✅ Terminal Livreur déconnecté.")
