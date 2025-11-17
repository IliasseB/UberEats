import redis
import time
import sys
import select
import json

# --- Connexion Redis ---
R = redis.Redis(decode_responses=True)
PUB = R.pubsub()
PUB.subscribe('commandes_client')

def traiter_commandes_restaurant():
    print("--- 👨‍🍳 Terminal du Restaurant 👨‍🍳 ---")
    print("En attente de nouvelles commandes...")

    for message in PUB.listen():
        if message['type'] == 'message' and message['channel'] == 'commandes_client':
            order_id = message['data']
            commande = R.hgetall(f"commande:{order_id}")
            
            if commande.get('statut') != "En attente d'acceptation":
                continue

            print(f"\n🔔 Nouvelle commande reçue : {order_id} !")
            print("=" * 50)
            print(f"   Client : {commande['nom_client']}")
            print(f"   Adresse : {commande['adresse_livraison']}")
            print(f"   Produit : {commande['Produit']}")
            print(f"   Coût : {commande['cout_commande']} $")
            if commande.get('message_client'):
                print(f"   Message du client : {commande['message_client']}")
            print("=" * 50)
            
            # --- Logique d'acceptation avec TIMER de 30 secondes ---
            decision = None
            timeout = 30
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                time_left = timeout - int(time.time() - start_time)
                sys.stdout.write(f"\rVoulez-vous accepter cette commande pour la préparer ? (oui/non) (il vous reste {time_left}s) : ")
                sys.stdout.flush()
                
                if sys.stdin in select.select([sys.stdin], [], [], 0.1)[0]:
                    decision = sys.stdin.readline().strip().lower()
                    break
            
            sys.stdout.write('\r' + ' ' * 100 + '\r') # Nettoyer la ligne
            sys.stdout.flush()
            
            if decision == "oui":
                R.hset(f"commande:{order_id}", "statut", "Acceptée par le restaurant")
                R.publish('notifications_client', json.dumps({'id_commande': order_id, 'statut': 'Acceptée par le restaurant'}))
                
                print("\n   Préparation de la commande...")
                time.sleep(5)
                
                R.hset(f"commande:{order_id}", "statut", "Prête pour le livreur")
                R.publish('annonces_livreur', order_id)
                
                print(f"✅ Commande {order_id} prête et publiée pour les livreurs.")
            else:
                # Annulation de la commande
                R.hset(f"commande:{order_id}", "statut", "Refusée")
                R.publish('notifications_client', json.dumps({'id_commande': order_id, 'statut': 'Refusée'}))
                print(f"\n❌ Commande {order_id} annulée (timeout ou refus).")
        
if __name__ == '__main__':
    try:
        traiter_commandes_restaurant()
    except KeyboardInterrupt:
        pass
    finally:
        print("\n✅ Terminal Restaurant déconnecté.")
