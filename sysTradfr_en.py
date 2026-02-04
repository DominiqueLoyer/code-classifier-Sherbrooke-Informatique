### Comment faire fonctionner votre traducteur

Ce nouveau script est une application complète. Voici les étapes pour la lancer.

#### Prérequis : Votre Modèle Entraîné

L'application a besoin du résultat de votre premier script. Après avoir lancé votre script d'entraînement, un dossier a été créé. Son nom ressemble à `Helsinki-NLP-opus-mt-fr-en-finetuned-fr-to-en...`. **Ce dossier est votre modèle. Vous en aurez besoin.**

#### Étape 1 : Créer un nouvel environnement virtuel

Il est préférable de créer un nouvel environnement propre pour cette application afin de ne pas mélanger les bibliothèques.

1.  Ouvrez votre Terminal.
2.  Allez sur votre Bureau (`cd Desktop`).
3.  Créez un nouvel environnement :
    ```bash
    python3 -m venv traducteur_env
    ```
4.  Activez-le :
    ```bash
    source traducteur_env/bin/activate
    ```
    Vous devriez voir `(traducteur_env)` au début de votre ligne de commande.

#### Étape 2 : Installer les nouvelles bibliothèques

Pendant que l'environnement est actif, installez les paquets nécessaires. **Attention, il y en a de nouveaux !**

```bash
pip install streamlit
pip install torch
pip install transformers
pip install sentencepiece
pip install PyMuPDF
```
* `streamlit` : Pour l'interface web.
* `torch`, `transformers`, `sentencepiece` : Pour faire fonctionner le modèle de traduction.
* `PyMuPDF` : Pour lire les fichiers PDF.

#### Étape 3 : Sauvegarder et configurer le nouveau script

1.  Copiez le code ci-dessus dans un nouveau fichier que vous nommerez par exemple `app_traduction.py`.
2.  **L'ÉTAPE LA PLUS IMPORTANTE :** Dans le script, trouvez la ligne :
    ```python
    MODEL_PATH = "chemin/vers/votre/modele_fine_tune"
    ```
3.  Remplacez `"chemin/vers/votre/modele_fine_tune"` par le **nom exact du dossier** créé par votre script d'entraînement. Assurez-vous que ce dossier se trouve au même endroit que votre script `app_traduction.py`, ou indiquez le chemin complet.

#### Étape 4 : Lancer l'application

1.  Assurez-vous que votre environnement `(traducteur_env)` est toujours actif dans le terminal.
2.  Lancez l'application avec la commande `streamlit` :
    ```bash
    streamlit run app_traduction.py
    ```

3.  Votre navigateur web devrait s'ouvrir automatiquement sur une nouvelle page. C'est votre application !

Vous pouvez maintenant uploader un PDF, cliquer sur le bouton "Traduire", et voir la magie opérer.