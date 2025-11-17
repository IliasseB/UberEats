import pymongo

URI = "mongodb+srv://iliassedevelop_db_user:Ib11052004@cluster0.fpu59ol.mongodb.net/"
CLIENT = pymongo.MongoClient(URI)
DB = CLIENT["UberEars"]
livreurs_col = DB["Livreur"]

# Mise à jour de tous les livreurs pour ajouter l'attribut 'etat'
livreurs_col.update_many({}, {"$set": {"etat": "Disponible"}})

print("L'attribut 'etat' a été ajouté à tous les livreurs.")
CLIENT.close()