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
    """Calcule le hash SHA-256 d'un fichier."""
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
        return None

def find_duplicates(folder):
    """Scanne un dossier pour trouver les fichiers avec un contenu identique."""
    print(f"\n--- ÉTAPE 1: Recherche des doublons dans : {folder} ---")
    hashes = defaultdict(list)
    excluded_dirs = ["Doublons", "Classement_Final"]
    files_to_scan = []
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = [d for d in dirnames if d not in excluded_dirs]
        for filename in filenames:
            files_to_scan.append(os.path.join(dirpath, filename))

    total_files = len(files_to_scan)
    if total_files == 0:
        return {}, []

    for i, filepath in enumerate(files_to_scan):
        try:
            progress = ((i + 1) / total_files) * 100
            sys.stdout.write(f"\rAnalyse des fichiers : {progress:.1f}% ({i+1}/{total_files})")
            sys.stdout.flush()
            if not os.path.islink(filepath) and os.path.getsize(filepath) > 0:
                file_hash = calculate_hash(filepath)
                if file_hash:
                    hashes[file_hash].append(filepath)
        except (FileNotFoundError, OSError):
            continue

    print("\nAnalyse des doublons terminée.")
    duplicates = {h: paths for h, paths in hashes.items() if len(paths) > 1}
    unique_files = [paths[0] for h, paths in hashes.items() if len(paths) == 1]
    return duplicates, unique_files

# =============================================================================
# --- ÉTAPE 2: TRAITEMENT AUTOMATIQUE ET PROTÉGÉ DES DOUBLONS ---
# =============================================================================

def get_readability_score(filename):
    """Attribue un score de 'lisibilité' à un nom de fichier."""
    score = len(filename)
    if any(c.isalpha() for c in filename): score += 20
    if filename.split('.')[0].isdigit(): score -= 10
    return score

def process_duplicates_safely(duplicates, base_folder, desktop_path):
    """
    Traite les doublons avec une règle de protection pour le Bureau uniquement.
    """
    if not duplicates:
        print("\n--- ÉTAPE 2: Traitement des doublons ---\nBonne nouvelle ! Aucun fichier en double à traiter.")
        return []

    print(f"\n--- ÉTAPE 2: Traitement automatique et protégé de {len(duplicates)} groupes de doublons ---")
    
    duplicates_folder = os.path.join(base_folder, "Doublons")
    os.makedirs(duplicates_folder, exist_ok=True)
    print(f"Les doublons non-protégés seront déplacés dans : {duplicates_folder}")

    files_kept = []
    for group_paths in duplicates.values():
        try:
            file_to_keep = None
            
            if desktop_path and any(p.startswith(desktop_path) for p in group_paths):
                desktop_files = [p for p in group_paths if p.startswith(desktop_path)]
                file_to_keep = max(desktop_files, key=os.path.getmtime)
                final_path = file_to_keep
                print(f"\n  -> Règle de priorité: Fichier du Bureau conservé tel quel : {os.path.basename(file_to_keep)}")
            else:
                file_to_keep = max(group_paths, key=os.path.getmtime)
                best_name = os.path.basename(max(group_paths, key=lambda p: get_readability_score(os.path.basename(p))))
                original_dir = os.path.dirname(file_to_keep)
                potential_new_path = os.path.join(original_dir, best_name)
                final_path = file_to_keep

                if file_to_keep != potential_new_path:
                    if not os.path.exists(potential_new_path):
                        os.rename(file_to_keep, potential_new_path)
                        final_path = potential_new_path
            
            files_kept.append(final_path)

            for path in group_paths:
                if path != file_to_keep:
                    if desktop_path and path.startswith(desktop_path):
                        print(f"  -> AVERTISSEMENT: Le doublon '{os.path.basename(path)}' est sur le Bureau et ne sera pas déplacé.")
                        continue
                    try:
                        shutil.move(path, os.path.join(duplicates_folder, os.path.basename(path)))
                    except Exception as e:
                        print(f"Erreur lors du déplacement du doublon {os.path.basename(path)}: {e}")

        except Exception as e:
            print(f"\nErreur lors du traitement d'un groupe de doublons : {e}")
            continue
            
    print("\nTraitement des doublons terminé.")
    return files_kept

# =============================================================================
# --- ÉTAPE 3: CLASSIFICATION IA (AVEC NOUVELLES TENTATIVES) ---
# =============================================================================

def learn_structure_from_path(path_to_learn):
    learned_categories = set()
    if not os.path.isdir(path_to_learn): return learned_categories
    print(f"Analyse de la structure de : {path_to_learn}...")
    for root, dirs, _ in os.walk(path_to_learn):
        for dir_name in dirs:
            if dir_name.startswith('.') or dir_name.lower() in ["attachments", "files", "images"]: continue
            clean_name = dir_name.replace('_', ' ').strip()
            if len(clean_name) > 3: learned_categories.add(clean_name)
    return learned_categories

def propose_categories_with_ai(files, learned_categories, api_key):
    """Propose des catégories pour une liste de fichiers en utilisant l'IA, par lots et avec nouvelles tentatives."""
    print(f"\n--- ÉTAPE 3: Proposition des catégories par IA pour {len(files)} fichiers ---")
    
    BATCH_SIZE = 75  # Taille de lot légèrement réduite
    MAX_RETRIES = 3 # Nombre maximum de nouvelles tentatives par lot
    BACKOFF_FACTOR = 2 # Multiplicateur pour le temps d'attente
    
    all_ai_classifications = {}
    total_files = len(files)
    
    for i in range(0, total_files, BATCH_SIZE):
        batch_files = files[i:i + BATCH_SIZE]
        batch_filenames = [os.path.basename(f) for f in batch_files]
        
        current_batch_num = (i // BATCH_SIZE) + 1
        total_batches = (total_files + BATCH_SIZE - 1) // BATCH_SIZE
        print(f"\nTraitement du lot {current_batch_num}/{total_batches}...")

        prompt = (f"En te basant sur cette liste de catégories apprises : {list(learned_categories)}. "
                  f"Pour la liste de noms de fichiers suivante : {json.dumps(batch_filenames)}. "
                  "Propose la catégorie la plus pertinente pour CHAQUE fichier. "
                  "Si aucune catégorie ne correspond, invente une catégorie pertinente et concise (2-4 mots). "
                  "Réponds UNIQUEMENT avec un objet JSON où chaque clé est un nom de fichier et sa valeur est la catégorie proposée.")
        
        payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
        apiUrl = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        
        for attempt in range(MAX_RETRIES):
            try:
                response = requests.post(apiUrl, json=payload, timeout=90)
                response.raise_for_status() # Lève une erreur pour les codes 4xx/5xx
                
                json_text = response.json()['candidates'][0]['content']['parts'][0]['text']
                json_text = json_text.strip().replace("```json", "").replace("```", "")
                
                batch_classifications = json.loads(json_text)
                all_ai_classifications.update(batch_classifications)
                print(f"Lot {current_batch_num} traité avec succès.")
                break # Sortir de la boucle de nouvelles tentatives si réussi

            except requests.exceptions.HTTPError as err:
                if err.response.status_code in [500, 503, 504] and (attempt + 1) < MAX_RETRIES:
                    wait_time = BACKOFF_FACTOR * (2 ** attempt)
                    print(f"  -> Échec temporaire du lot {current_batch_num} (tentative {attempt + 1}/{MAX_RETRIES}): {err.response.status_code}. Nouvelle tentative dans {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    print(f"\n[ERREUR HTTP] Échec final du lot {current_batch_num}: {err.response.status_code} {err.response.reason}")
                    print("Ce lot sera ignoré. Le script continuera avec les lots suivants.")
                    break
            except Exception as e:
                print(f"\n[ERREUR] Échec du lot {current_batch_num} : {e}")
                print("Ce lot sera ignoré.")
                break
        
        # Petite pause pour ne pas surcharger l'API entre les lots réussis
        time.sleep(1)

    # Re-mapper les noms de fichiers aux chemins complets
    final_plan = {f: all_ai_classifications.get(os.path.basename(f), "Non Classé") for f in files}
    print("\nProposition des catégories par IA terminée.")
    return final_plan


# =============================================================================
# --- ÉTAPE 4: VALIDATION DES CATÉGORIES ---
# =============================================================================

def validate_categories(classification_plan):
    if not classification_plan: return set()
    proposed_categories = sorted(list(set(classification_plan.values())))
    print("\n--- ÉTAPE 4: Validation des catégories proposées ---")
    print("Veuillez choisir les catégories que vous souhaitez créer comme dossiers.")
    for i, cat_name in enumerate(proposed_categories): print(f"  {i+1}) {cat_name}")
    validated_categories = set()
    while True:
        try:
            choices_str = input("\nEntrez les numéros (ex: 1,3,4), ou 'toutes' : ")
            if choices_str.lower() == 'toutes': return set(proposed_categories)
            chosen_indices = [int(i.strip()) - 1 for i in choices_str.split(',')]
            for index in chosen_indices:
                if 0 <= index < len(proposed_categories): validated_categories.add(proposed_categories[index])
            if validated_categories:
                print("\nCatégories validées :", ", ".join(validated_categories))
                return validated_categories
        except ValueError:
            print("[ERREUR] Entrée invalide.")

# =============================================================================
# --- ÉTAPE 5: ORGANISATION FINALE ---
# =============================================================================

def execute_final_organization(base_folder, classification_plan, validated_categories, desktop_path):
    """Crée les dossiers et déplace les fichiers, EN PROTÉGEANT LE BUREAU."""
    print("\n--- ÉTAPE 5: Organisation finale des fichiers ---")
    output_root = os.path.join(base_folder, "Classement_Final")
    os.makedirs(output_root, exist_ok=True)
    print(f"Les fichiers seront déplacés et organisés dans : {output_root}")

    for cat in validated_categories: os.makedirs(os.path.join(output_root, cat), exist_ok=True)
    unclassified_dir = os.path.join(output_root, "Non Classé")
    os.makedirs(unclassified_dir, exist_ok=True)

    for i, (original_path, category) in enumerate(classification_plan.items()):
        sys.stdout.write(f"\rDéplacement des fichiers : {((i + 1) / len(classification_plan)) * 100:.1f}%")
        sys.stdout.flush()

        if not os.path.exists(original_path): continue
        
        if desktop_path and original_path.startswith(desktop_path):
            continue

        target_dir = os.path.join(output_root, category) if category in validated_categories else unclassified_dir
        try:
            shutil.move(original_path, os.path.join(target_dir, os.path.basename(original_path)))
        except Exception as e:
            print(f"\n[ERREUR] Impossible de déplacer {original_path}. Erreur: {e}")
            
    print("\n\nL'organisation finale est terminée !")
    print(f"Vos fichiers sont maintenant organisés dans le dossier : {output_root}")
    print(f"Note : les fichiers sur votre Bureau n'ont pas été déplacés.")

# =============================================================================
# --- FONCTION PRINCIPALE (main) ---
# =============================================================================

def main():
    try:
        home = os.path.expanduser('~')
        
        desktop_path = ""
        potential_desktop_paths = [os.path.join(home, 'Desktop'), os.path.join(home, 'Bureau')]
        for path in potential_desktop_paths:
            if os.path.isdir(path):
                desktop_path = path
                break
        
        print("--- Assistant d'Organisation v13 (avec Nouvelles Tentatives) ---")
        if desktop_path: print(f"Règle de protection activée pour le Bureau : {desktop_path}")
        
        api_key = input("Veuillez coller votre clé API Google AI Studio ici : ").strip()
        if not api_key:
            print("Aucune clé API fournie. La classification par IA sera désactivée.")
        
        obsidian_path = input("1. (Optionnel) Glissez-déposez votre coffre Obsidian pour apprendre : ").strip().strip("'\"")
        notion_path = input("2. (Optionnel) Glissez-déposez votre export Notion pour apprendre : ").strip().strip("'\"")
        
        learned_categories = learn_structure_from_path(obsidian_path)
        learned_categories.update(learn_structure_from_path(notion_path))
        if learned_categories: print(f"\nApprentissage terminé. {len(learned_categories)} catégories potentielles apprises.")

        folder_path = input("\n3. Maintenant, glissez-déposez le dossier principal à analyser : ").strip().strip("'\"")
        if not os.path.isdir(folder_path):
            print("\nErreur : Le chemin fourni n'est pas un dossier valide.")
            return

        duplicates, unique_files = find_duplicates(folder_path)
        files_kept_after_dedup = process_duplicates_safely(duplicates, folder_path, desktop_path)
        
        all_files_to_classify = list(set(unique_files + files_kept_after_dedup))
        all_files_to_classify = [f for f in all_files_to_classify if os.path.exists(f)]

        if not all_files_to_classify:
            print("\nIl ne reste aucun fichier à classer. Opération terminée.")
            return

        classification_plan = {}
        if api_key:
            classification_plan = propose_categories_with_ai(all_files_to_classify, learned_categories, api_key)
        else:
            classification_plan = {f: "Non Classé" for f in all_files_to_classify}

        validated_categories = validate_categories(classification_plan)

        if validated_categories:
            confirm = input("\nPrêt à lancer l'organisation finale ? (o/n) > ").lower()
            if confirm == 'o':
                execute_final_organization(folder_path, classification_plan, validated_categories, desktop_path)
            else:
                print("\nOpération finale annulée.")
        else:
            print("\nAucune catégorie validée. Opération annulée.")

    except (EOFError, KeyboardInterrupt):
        print("\n\nProgramme interrompu par l'utilisateur.")
    except Exception as e:
        print(f"\nUne erreur inattendue est survenue : {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
