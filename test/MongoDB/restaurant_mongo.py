import pymongo
import time
import sys
import select

URI = "mongodb+srv://iliassedevelop_db_user:Ib11052004@cluster0.fpu59ol.mongodb.net/"
CLIENT = pymongo.MongoClient(URI)
DB = CLIENT["UberEars"]

def traiter_commandes_restaurant():
    print("--- 👨‍🍳 Terminal du Restaurant 👨‍🍳 ---")
    print("En attente de nouvelles commandes...")

    pipeline = [
        {"$match": {"operationType": "insert", "fullDocument.statut_commande": "En attente d'acceptation"}}
    ]

    with DB["Commandes"].watch(pipeline) as stream:
        for change in stream:
            commande = change['fullDocument']
            
            print(f"\n🔔 Nouvelle commande reçue : {commande['id_commande']} !")
            print("=" * 50)
            print(f"   Client : {commande['nom_client']}")
            print(f"   Adresse : {commande['adresse_livraison']}")
            print(f"   Produit : {commande['Produit']}")
            print(f"   Coût : {commande['cout_commande']} $")
            # Affichage du message du client s'il existe
            if commande.get('message_client'):
                print(f"   Message du client : {commande['message_client']}")
            print("=" * 50)
            
            print("Vous avez 30 secondes pour accepter la commande.")
        
            
            
            start_time = time.time()
            decision = ""
            while time.time() - start_time < 30:
                sys.stdout.write(f"\rSouhaitez vous accepter la commande (oui/non)? | (il vous reste {30 - int(time.time() - start_time)}s) : ")
                sys.stdout.flush()
                if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
                    decision = sys.stdin.readline().strip()
                    break
                time.sleep(0.1)

                
                if sys.stdin in select.select([sys.stdin], [], [], 0.1)[0]:
                    decision = sys.stdin.readline().strip().lower()
                    break
            
            if decision == "oui":
                DB["Commandes"].update_one(
                    {"_id": commande["_id"]},
                    {"$set": {"statut_commande": "Acceptée par le restaurant"}}
                )
                
                print("\n   Préparation de la commande...")
                time.sleep(5)
                DB["Commandes"].update_one(
                    {"_id": commande["_id"]},
                    {"$set": {"statut_commande": "Prête pour le livreur"}}
                )
                print(f"✅ Commande {commande['id_commande']} prête et publiée pour les livreurs.")
            else:
                print(f"\n❌ Commande {commande['id_commande']} annulée (timeout ou refus).")
                DB["Commandes"].update_one(
                    {"_id": commande["_id"]},
                    {"$set": {"statut_commande": "Refusée"}}
                )
            print("--- 👨‍🍳 Terminal du Restaurant 👨‍🍳 ---")
            print("En attente de nouvelles commandes...")
        
        time.sleep(2)

if __name__ == "__main__":
    try:
        traiter_commandes_restaurant()
    finally:
        CLIENT.close()
        print("\n✅ Terminal Restaurant déconnecté.")