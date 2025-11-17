import redis
import json
import os
import sys

# --- Connexion Redis ---
R = redis.Redis(decode_responses=True)

# Détermine le chemin d'accès au dossier du script lui-même
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# Si les fichiers sont dans le même dossier, SCRIPT_DIR est le BASE_DIR
BASE_DIR = SCRIPT_DIR 

def load_json_file(filename, key_in_file):
    """Charge les données JSON à partir d'un fichier spécifié et gère les erreurs."""
    filepath = os.path.join(BASE_DIR, filename)
    
    # Vérifie si le fichier existe explicitement
    if not os.path.exists(filepath):
        print(f"❌ Erreur: Le fichier '{filename}' est INTROUVABLE. Chemin recherché : {filepath}")
        return []
        
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Utilise .get() pour gérer les cas où la clé principale est absente
            return data.get(key_in_file, [])
    except Exception as e:
        print(f"❌ Erreur critique lors de la lecture/décodage de {filename}: {e}")
        return []

def init_redis_data():
    R.flushall() 
    print("✅ Base de données Redis vidée.")

    # --- 1. CHARGEMENT DES DONNÉES DEPUIS LES FICHIERS ---
    
    client_data = load_json_file('client_mango.json', 'clients')
    livreur_data = load_json_file('livreur_mango.json', 'livreurs')
    restaurant_data = load_json_file('restaurant_mango.json', 'restaurants')
    menu_data = load_json_file('menu_mango.json', 'menu')
    
    # Vérification des données critiques
    if not all([client_data, livreur_data, restaurant_data, menu_data]):
        print("❌ INITIALISATION ÉCHOUÉE : Données de base manquantes ou illisibles.")
        return

    # --- 2. POPULER REDIS ---

    data_sources = {
        'client': (client_data, 'id_client'),
        'livreur': (livreur_data, 'id_livreur'),
        'restaurant': (restaurant_data, 'restaurant_id')
    }

    for entity_name, (data_list, id_key) in data_sources.items():
        if not data_list: continue
        
        for item in data_list:
            if entity_name == 'livreur':
                item['etat'] = 'Disponible'
                # Le solde doit être une chaîne pour le HASH Redis
                item['solde'] = str(item['solde']) 
            
            entity_id = item.get(id_key)
            if entity_id:
                R.hmset(f"{entity_name}:{entity_id}", item)
        print(f"✅ {len(data_list)} entités '{entity_name}' chargées.")

    R.set('menus:data', json.dumps(menu_data))
    print(f"✅ {len(menu_data)} produits du menu chargés.")


if __name__ == '__main__':
    try:
        init_redis_data()
    except Exception as e:
        print(f"❌ Une erreur fatale est survenue lors de l'initialisation : {e}")