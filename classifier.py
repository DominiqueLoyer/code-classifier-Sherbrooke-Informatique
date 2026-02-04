import os
import sys
import hashlib
import shutil
import json
import requests
from collections import defaultdict
import time

# =============================================================================
# --- ÉTAPE 1: RECHERCHE DE DOUBLONS ---
# =============================================================================

def calculate_hash(filepath, block_size=65536):
    """Calcule le hash SHA-256 d'un fichier pour identifier les doublons."""
    sha256 = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            while True:
                data = f.read(block_size)
                if not data:
                    break
                sha256.update(data)
        return sha256.hexdigest()
    except (IOError, FileNotFoundError):
        # Ignore les fichiers qui sont illisibles ou qui ont disparu pendant le scan.
        return None

def find_duplicates(folder, desktop_path):
    """
    Scanne un dossier pour trouver les fichiers avec un contenu identique.
    Retourne un dictionnaire où les clés sont les hash et les valeurs sont les listes de chemins de fichiers.
    """
    print(f"\n--- ÉTAPE 1: Recherche des doublons dans le dossier : {folder} ---")
    hashes = defaultdict(list)
    files_to_scan = []
    # On ne parcourt l'arborescence qu'une seule fois pour la performance
    for dirpath, _, filenames in os.walk(folder):
        # On s'assure de ne pas scanner le futur dossier de sortie
        if "Classement_Final" in dirpath:
            continue
        # On ne scanne pas le bureau s'il n'est pas le dossier de départ
        if desktop_path and desktop_path in dirpath and desktop_path != folder:
             continue
        for filename in filenames:
            files_to_scan.append(os.path.join(dirpath, filename))

    total_files = len(files_to_scan)
    if total_files == 0:
        print("\nLe dossier est vide ou inaccessible.")
        return {}, []

    for i, filepath in enumerate(files_to_scan):
        try:
            progress = ((i + 1) / total_files) * 100
            sys.stdout.write(f"\rAnalyse des fichiers : {progress:.1f}% ({i+1}/{total_files})")
            sys.stdout.flush()

            # CORRECTION: On gère l'erreur si le fichier est supprimé pendant le scan
            # On ignore les raccourcis et les fichiers vides
            if not os.path.islink(filepath) and os.path.getsize(filepath) > 0:
                file_hash = calculate_hash(filepath)
                if file_hash:
                    hashes[file_hash].append(filepath)
        except FileNotFoundError:
            # Le fichier a été supprimé pendant le scan (ex: un fichier temporaire).
            # On l'ignore et on continue tranquillement.
            continue

    print("\nAnalyse des doublons terminée.")
    
    # Sépare les fichiers uniques des doublons
    duplicates = {h: paths for h, paths in hashes.items() if len(paths) > 1}
    unique_files = [paths[0] for h, paths in hashes.items() if len(paths) == 1]
    
    return duplicates, unique_files

# =============================================================================
# --- ÉTAPE 2: TRAITEMENT DES DOUBLONS (INTERACTIF ET PROTÉGÉ) ---
# =============================================================================

def get_readability_score(filename):
    """
    Attribue un score de "lisibilité" à un nom de fichier.
    Un score élevé signifie un nom plus descriptif.
    """
    score = len(filename)
    if any(c.isalpha() for c in filename):
        score += 20
    if filename.split('.')[0].isdigit():
        score -= 10
    return score

def process_duplicates(duplicates, desktop_path):
    """
    Pour chaque groupe de doublons, choisit le fichier à garder selon les nouvelles règles.
    Retourne la liste des fichiers à garder et ceux à ignorer.
    """
    if not duplicates:
        print("\n--- ÉTAPE 2: Traitement des doublons ---\nBonne nouvelle ! Aucun fichier en double n'a été trouvé.")
        return [], []

    print(f"\n--- ÉTAPE 2: Traitement de {len(duplicates)} groupes de doublons (mode interactif) ---")
    
    files_to_keep = []
    files_to_delete = []

    for group_paths in duplicates.values():
        group_paths.sort()
        
        best_file_to_keep = None
        final_name = ""

        # RÈGLE 1: PRIORITÉ AU FICHIER DU BUREAU (DESKTOP)
        desktop_files = []
        if desktop_path: # Vérifie si un chemin de bureau a été trouvé
            desktop_files = [p for p in group_paths if p.startswith(desktop_path)]

        if desktop_files:
            # On conserve le fichier du bureau (le plus récent si plusieurs sur le bureau)
            best_file_to_keep = max(desktop_files, key=os.path.getmtime)
            final_name = os.path.basename(best_file_to_keep) # Le nom d'origine est conservé
            print(f"\n  Groupe de doublons :")
            print(f"    -> RÈGLE DE PRIORITÉ: Fichier du Bureau conservé : '{final_name}' (nom original protégé)")

        else:
            # RÈGLE 2: AUCUN FICHIER DU BUREAU -> ON GARDE LE PLUS RÉCENT
            best_file_to_keep = max(group_paths, key=os.path.getmtime)
            
            # RÈGLE 3: NOMMAGE INTERACTIF
            # Propose le nom le plus "lisible" du groupe comme suggestion
            suggested_name = os.path.basename(max(group_paths, key=lambda p: get_readability_score(os.path.basename(p))))
            
            print(f"\n  Groupe de doublons :")
            print(f"    -> Fichier à conserver (le plus récent) : '{os.path.basename(best_file_to_keep)}'")
            print(f"    -> Suggestion de nom : '{suggested_name}'")
            
            new_name_input = input("    -> Appuyez sur Entrée pour accepter la suggestion, ou entrez un nouveau nom (avec extension) : ").strip()
            
            if new_name_input:
                final_name = new_name_input
            else:
                final_name = suggested_name
            print(f"    -> Nom final retenu : '{final_name}'")

        # Ajoute le fichier choisi à la liste des fichiers à conserver
        files_to_keep.append({'original_path': best_file_to_keep, 'new_name': final_name})
        
        # Les autres fichiers du groupe sont marqués pour être ignorés
        for path in group_paths:
            if path != best_file_to_keep:
                files_to_delete.append(path)
                print(f"    -> Doublon à ignorer : '{os.path.basename(path)}'")

    print("\nTraitement des doublons terminé.")
    return files_to_keep, files_to_delete


# =============================================================================
# --- ÉTAPE 3: CLASSIFICATION AUTOMATIQUE (LOCALE + IA) ---
# =============================================================================

# Définition des catégories et des mots-clés associés
CATEGORIES = {
    "DIC9001": ["dic-9001", "dic9001", "fondements", "tendances"],
    "DIC9050": ["dic-9050", "dic9050"],
    "DIC9270": ["dic-9270", "dic9270", "séminaire"],
    "DIC9335": ["dic-9335", "dic9335", "science du web"],
    "DIC9345": ["dic-9345", "dic9345", "taln", "langage naturel"],
    "DIC9251": ["dic-9251", "dic9251", "modélisation"],
    "DIC9401": ["dic-9401", "dic9401", "examen général"],
    "UQAM": ["uqam"],
    "Autres": [], # Reste par défaut
}
MANUAL_CLASSIFICATION_KEY = "À Classer Manuellement"

def classify_files_locally(files_to_classify):
    """Tente de classer les fichiers en se basant sur des mots-clés dans leur nom."""
    classified = {}
    unclassified = []
    
    for file_info in files_to_classify:
        # Utilise le nouveau nom pour la classification
        filename = file_info['new_name'].lower()
        filepath = file_info['original_path']
        found = False
        for category, keywords in CATEGORIES.items():
            if any(keyword in filename for keyword in keywords):
                classified[filepath] = category
                found = True
                break
        if not found:
            unclassified.append(file_info)
            
    return classified, unclassified

def batch_classify_with_ai(files_to_classify, categories_list):
    """Envoie une liste de noms de fichiers à l'API Gemini pour une classification en lot."""
    print(f"\nDemande de classification à l'IA pour {len(files_to_classify)} fichiers restants...")
    
    # Utilise les noms finaux (choisis par l'utilisateur) pour la classification
    filenames = [f['new_name'] for f in files_to_classify]
    
    prompt = f"""
    Voici une liste de noms de fichiers : {json.dumps(filenames)}.
    Classe chaque nom de fichier dans l'une des catégories suivantes : {categories_list}.
    Si tu es incertain, utilise la catégorie '{MANUAL_CLASSIFICATION_KEY}'.
    Réponds UNIQUEMENT avec un objet JSON où chaque clé est un nom de fichier et sa valeur est la catégorie.
    Exemple: {{"rapport_dic9345.pdf": "DIC9345", "photo_vacances.jpg": "{MANUAL_CLASSIFICATION_KEY}"}}
    """

    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    apiKey = "" 
    apiUrl = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={apiKey}"
    
    try:
        response = requests.post(apiUrl, json=payload, timeout=60)
        response.raise_for_status()
        
        json_text = response.json()['candidates'][0]['content']['parts'][0]['text']
        json_text = json_text.strip().replace("```json", "").replace("```", "")
        
        ai_classifications = json.loads(json_text)
        
        final_classifications = {}
        # Crée une map du nouveau nom vers le chemin original
        new_name_to_path_map = {f['new_name']: f['original_path'] for f in files_to_classify}

        for name, category in ai_classifications.items():
            if name in new_name_to_path_map:
                original_path = new_name_to_path_map[name]
                final_classifications[original_path] = category if category in categories_list else MANUAL_CLASSIFICATION_KEY
        
        print("Classification par IA terminée.")
        return final_classifications

    except requests.exceptions.RequestException as e:
        print(f"\n[ERREUR] Problème de connexion à l'API : {e}")
    except (json.JSONDecodeError, KeyError, IndexError) as e:
        print(f"\n[ERREUR] Impossible d'analyser la réponse de l'IA : {e}")
    
    return {f['original_path']: MANUAL_CLASSIFICATION_KEY for f in files_to_classify}

# =============================================================================
# --- ÉTAPE 4: VALIDATION MANUELLE ---
# =============================================================================

def manual_classification_step(classification_plan, path_to_name_map, manual_categories):
    """Permet à l'utilisateur de valider et de corriger la classification."""
    
    files_to_manually_classify = [
        path for path, cat in classification_plan.items() if cat == MANUAL_CLASSIFICATION_KEY
    ]
    
    if not files_to_manually_classify:
        print("\n--- ÉTAPE 4: Validation Manuelle ---\nExcellente nouvelle ! Tous les fichiers ont été classés automatiquement.")
        return classification_plan
        
    print(f"\n--- ÉTAPE 4: Validation Manuelle ({len(files_to_manually_classify)} fichiers à vérifier) ---")
    
    for filepath in files_to_manually_classify:
        # Affiche le nom final choisi par l'utilisateur
        display_name = path_to_name_map.get(filepath, os.path.basename(filepath))
        print(f"\nFichier : {display_name}")
        
        for i, cat_name in enumerate(manual_categories):
            print(f"  {i+1}) {cat_name}")
        
        while True:
            try:
                choice = input("Dans quelle catégorie classer ce fichier ? (Entrez un numéro) > ")
                chosen_category = manual_categories[int(choice) - 1]
                classification_plan[filepath] = chosen_category
                print(f" -> Classé dans : {chosen_category}\n")
                break
            except (ValueError, IndexError):
                print("[ERREUR] Veuillez entrer un numéro valide de la liste.")

    print("Validation manuelle terminée.")
    return classification_plan

# =============================================================================
# --- ÉTAPE 5: EXÉCUTION DU CLASSEMENT ---
# =============================================================================

def execute_classification(base_folder, classification_plan, files_to_keep_info):
    """Crée les dossiers et copie les fichiers selon le plan final."""
    print("\n--- ÉTAPE 5: Création des dossiers de destination ---")
    
    print("\nOù souhaitez-vous créer le dossier 'Classement_Final' ?")
    print(f"1) Dans le dossier analysé ({base_folder})")
    print("2) Choisir un autre emplacement")
    
    destination_folder = ""
    while True:
        choice = input("Votre choix (1 ou 2) ? > ").strip()
        if choice == '1':
            destination_folder = base_folder
            break
        elif choice == '2':
            destination_folder = input("Veuillez glisser-déposer le dossier de destination ici : ").strip().strip("'\"")
            if os.path.isdir(destination_folder):
                break
            else:
                print("[ERREUR] Le chemin fourni n'est pas un dossier valide.")
        else:
            print("[ERREUR] Choix invalide.")
            
    output_root = os.path.join(destination_folder, "Classement_Final")
    os.makedirs(output_root, exist_ok=True)
    print(f"\nLes fichiers seront copiés et organisés dans : {output_root}")

    path_to_new_name_map = {info['original_path']: info['new_name'] for info in files_to_keep_info}
    
    total_files_to_copy = len(classification_plan)
    for i, (original_path, category) in enumerate(classification_plan.items()):
        progress = ((i + 1) / total_files_to_copy) * 100
        sys.stdout.write(f"\rCopie des fichiers : {progress:.1f}%")
        sys.stdout.flush()

        category_dir = os.path.join(output_root, category)
        os.makedirs(category_dir, exist_ok=True)
        
        final_filename = path_to_new_name_map.get(original_path, os.path.basename(original_path))
        destination_path = os.path.join(category_dir, final_filename)
        
        if os.path.exists(destination_path):
            name, ext = os.path.splitext(final_filename)
            destination_path = os.path.join(category_dir, f"{name}_copie_{int(time.time())}{ext}")

        try:
            shutil.copy2(original_path, destination_path)
        except Exception as e:
            print(f"\n[ERREUR] Impossible de copier {original_path} vers {destination_path}. Erreur: {e}")
            
    print("\n\nLe classement et la copie sont terminés avec succès !")
    print(f"Vos fichiers sont maintenant organisés dans le dossier : {output_root}")


# =============================================================================
# --- FONCTION PRINCIPALE (main) ---
# =============================================================================

def main():
    try:
        # --- Apprentissage des catégories (Obsidian) ---
        global CATEGORIES
        
        obsidian_path_input = input("Optionnel : Glissez-déposez votre coffre Obsidian pour apprendre votre classement, ou appuyez sur Entrée pour ignorer : ").strip().strip("'\"")
        if os.path.isdir(obsidian_path_input):
            print("Analyse de la structure de votre coffre Obsidian...")
            for root, dirs, _ in os.walk(obsidian_path_input):
                for dir_name in dirs:
                    # Ignore les dossiers cachés d'Obsidian
                    if dir_name == ".obsidian":
                        continue
                    # Ajoute le nom du dossier comme une nouvelle catégorie s'il n'existe pas
                    if dir_name not in CATEGORIES:
                        print(f"  -> Nouvelle catégorie apprise : '{dir_name}'")
                        CATEGORIES[dir_name] = [dir_name.lower()]
            print("Apprentissage terminé.")


        folder_path = input("\nVeuillez glisser-déposer le dossier à analyser ici, puis appuyez sur Entrée : ").strip().strip("'\"")

        if not os.path.isdir(folder_path):
            print("\nErreur : Le chemin fourni n'est pas un dossier valide.")
            return

        # Détecter le chemin du Bureau pour la protection des fichiers
        home = os.path.expanduser('~')
        desktop_path_fr = os.path.join(home, 'Bureau')
        desktop_path_en = os.path.join(home, 'Desktop')
        desktop_path = ""
        if os.path.isdir(desktop_path_fr):
            desktop_path = desktop_path_fr
        elif os.path.isdir(desktop_path_en):
            desktop_path = desktop_path_en
        
        if desktop_path:
            print(f"\nINFO: Protection activée pour les fichiers du Bureau ({desktop_path})")

        # Étape 1 & 2: Trouver et traiter les doublons de manière interactive
        duplicates, unique_files_paths = find_duplicates(folder_path, desktop_path)
        files_to_keep_from_duplicates, files_to_delete = process_duplicates(duplicates, desktop_path)
        
        # Confirmation avant de continuer si des doublons sont ignorés
        if files_to_delete:
            print("\n--- Confirmation requise ---")
            print(f"{len(files_to_delete)} fichiers doublons ont été identifiés et seront ignorés (non copiés).")
            confirm_ignore = input("Voulez-vous continuer le processus de classement ? (o/n) > ").lower().strip()
            if confirm_ignore != 'o':
                print("\nOpération annulée par l'utilisateur.")
                return

        # Liste complète de tous les fichiers à garder et à classer
        files_to_classify_info = files_to_keep_from_duplicates + \
            [{'original_path': p, 'new_name': os.path.basename(p)} for p in unique_files_paths]
        
        if not files_to_classify_info:
            print("\nAucun fichier à classer.")
            return

        print(f"\nTotal de {len(files_to_classify_info)} fichiers uniques à classer.")
        path_to_name_map = {f['original_path']: f['new_name'] for f in files_to_classify_info}

        # Étape 3: Classification automatique
        print("\n--- ÉTAPE 3: Lancement de la classification automatique ---")
        classified_locally, remaining_for_ai = classify_files_locally(files_to_classify_info)
        print(f"{len(classified_locally)} fichiers classés localement par mots-clés.")

        # Prépare la liste des catégories pour l'IA et la validation manuelle
        all_categories = sorted(list(set(list(CATEGORIES.keys()) + ["UQAM", "Autres"])))

        ai_classifications = {}
        if remaining_for_ai:
            categories_list_for_ai = all_categories + [MANUAL_CLASSIFICATION_KEY]
            ai_classifications = batch_classify_with_ai(remaining_for_ai, categories_list_for_ai)
        
        final_plan = {**classified_locally, **ai_classifications}
        
        # Étape 4: Validation manuelle par l'utilisateur
        final_plan = manual_classification_step(final_plan, path_to_name_map, all_categories)
        
        # Résumé avant action finale
        print("\n--- Résumé du plan de classement final ---")
        summary = defaultdict(list)
        for path, cat in final_plan.items():
            summary[cat].append(path_to_name_map.get(path, os.path.basename(path)))
        
        for cat, files in summary.items():
            print(f"\nCatégorie '{cat}' ({len(files)} fichiers):")
            for f_name in files[:5]:
                print(f"  - {f_name}")
            if len(files) > 5:
                print(f"  - ... et {len(files) - 5} autres.")
        
        # Étape 5: Exécution
        confirm = input("\nÊtes-vous prêt à créer les dossiers et à copier les fichiers ? (o/n) > ").lower()
        if confirm == 'o':
            execute_classification(folder_path, final_plan, files_to_classify_info)
        else:
            print("\nOpération finale annulée.")

    except (EOFError, KeyboardInterrupt):
        print("\n\nProgramme interrompu par l'utilisateur.")
    except Exception as e:
        print(f"\nUne erreur inattendue est survenue : {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
