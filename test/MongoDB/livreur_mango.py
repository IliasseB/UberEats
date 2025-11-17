import pymongo
import time
import random
import math
import sys
import select

URI = "mongodb+srv://iliassedevelop_db_user:Ib11052004@cluster0.fpu59ol.mongodb.net/"
CLIENT = pymongo.MongoClient(URI)
DB = CLIENT["UberEars"]

# Vitesse moyenne des livreurs en km/h
VITESSES_MOYENNES = {
    "Voiture": 45,
    "Scooter": 35,
    "Vélo": 15
}

def calculer_temps_livraison(distance_km, transport_type, avg_preparation_time=15):
    speed_kmh = VITESSES_MOYENNES.get(transport_type, 30)
    speed_km_par_minute = speed_kmh / 60
    delivery_time_min = (distance_km / speed_km_par_minute) + avg_preparation_time + 5
    return math.ceil(delivery_time_min)

def chercher_courses_livreur():
    print("--- 🛵 Terminal du Livreur 🛵 ---")
    print("En attente d'annonces de livraison...")

    pipeline = [
        {"$match": {"operationType": "update", "updateDescription.updatedFields.statut_commande": "Prête pour le livreur"}}
    ]

    with DB["Commandes"].watch(pipeline, full_document='updateLookup') as stream:
        for change in stream:
            livreur_disponible = DB["Livreur"].find_one({"etat": "Disponible"})
            
            if livreur_disponible:
                commande = change['fullDocument']
                
                temps_estime = calculer_temps_livraison(commande['distance'], livreur_disponible['transport'])
                
                # Conversion de la rémunération en float pour le calcul et la mise à jour
                try:
                    remuneration_float = float(commande['remuneration_livreur'])
                except ValueError:
                    remuneration_float = 0.0
                
                print(f"\n🔔 Nouvelle course disponible pour vous, {livreur_disponible['Prénom']} !")
                print("=" * 50)
                print(f"   Restaurant : {commande['nom_restaurant']}")
                print(f"   Adresse restaurant : {commande['adresse_restaurant']}")
                print(f"   Adresse client : {commande['adresse_livraison']}")
                print(f"   Distance : {commande['distance']} km")
                print(f"   ⏱️ Temps estimé : {temps_estime} minutes")
                print(f"   💰 Rémunération : {commande['remuneration_livreur']} $")
                print("=" * 50)
                
                decision = input("Voulez-vous accepter cette course ? (oui/non) : ").lower()

                if decision == 'oui':
                    # Mise à jour des détails de la commande avec le livreur et son statut
                    DB["Livreur"].update_one(
                        {"_id": livreur_disponible["_id"]},
                        {"$set": {"etat": "En cours de livraison"}}
                    )
                    DB["Commandes"].update_one(
                        {"_id": commande["_id"]},
                        {"$set": {
                            "id_livreur": livreur_disponible["id_livreur"],
                            "statut_commande": "En cours",
                            "temps_estimee": int(temps_estime),
                            "remuneration_float": remuneration_float, # Stocke la rémunération en float
                            "livreur_details": {
                                "nom": f"{livreur_disponible['Prénom']} {livreur_disponible['Nom']}",
                                "transport": livreur_disponible['transport'],
                                "numero_telephone": livreur_disponible['numero_telephone']
                            }
                        }}
                    )

                    print(f"✅ Course acceptée. Votre état est maintenant 'En cours de livraison'.")
                    print(f"   Veuillez livrer la commande {commande['id_commande']} à {commande['adresse_livraison']}.")
                    
                    input("Appuyez sur Entrée une fois arrivé chez le client...")
                    
                    start_time = time.time()
                    code_entree = ""
                    while time.time() - start_time < 60:
                        sys.stdout.write(f"\rVeuillez entrer le code de confirmation (il vous reste {60 - int(time.time() - start_time)}s) : ")
                        sys.stdout.flush()
                        if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
                            code_entree = sys.stdin.readline().strip()
                            break
                        time.sleep(0.1)
                    
                    # Logique de validation et de mise à jour du solde
                    
                    # On vérifie d'abord si le délai est écoulé
                    # (si code_entree est vide ET que le temps est >= 60s) fin de la commande
                    if not code_entree and (time.time() - start_time) >= 60:
                        
                        print("\n❌ Délai de 60 secondes dépassé. La course est annulée.")
                        
                        # 1. On remet le livreur en "Disponible"
                        DB["Livreur"].update_one(
                            {"_id": livreur_disponible["_id"]},
                            {"$set": {"etat": "Disponible"}}
                        )
                        # 2. On met à jour la commande comme annulée
                        DB["Commandes"].update_one(
                            {"_id": commande["_id"]},
                            {"$set": {"statut_commande": "Annulée par le livreur"}}
                        )

                    # Si le code est bon (et qu'on n'a pas time-out)
                    elif code_entree == commande['code_confirmation']:
                        
                        # --- Mise à jour du SOLDE et de l'état ---
                        DB["Livreur"].update_one(
                            {"_id": livreur_disponible["_id"]},
                            {"$set": {"etat": "Disponible"},
                             "$inc": {"solde": remuneration_float}} # Incrémente le solde
                        )
                        DB["Commandes"].update_one(
                            {"_id": commande["_id"]},
                            {"$set": {"statut_commande": "Terminée"}}
                        )
                        print(f"\n✅ Code de confirmation correct. Livraison terminée. {remuneration_float:.2f} $ ont été ajouté à votre solde.")
                        
                    # Si on est ici, c'est que le code a été entré avant 60s, mais qu'il est FAUX
                    else:
                        print("\n❌ Code de confirmation incorrect. Votre état reste 'En cours de livraison'.")
                        
                else:
                    print("❌ Course refusée. Recherche d'autres annonces...")
            
            # Message pour indiquer la reprise de la surveillance des annonces
            print("--- 🛵 Terminal du Livreur 🛵 ---")
            print("En attente d'annonces de livraison...")
        
        time.sleep(2)

if __name__ == "__main__":
    try:
        chercher_courses_livreur()
    finally:
        CLIENT.close()
        print("\n✅ Terminal Livreur déconnecté.")