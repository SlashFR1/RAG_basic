# src/ingestion.py

import os
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
import chromadb
from chromadb.utils import embedding_functions
from langchain_chroma import Chroma

# configurer votre clé API OpenAI
# os.environ["OPENAI_API_KEY"] = "VOTRE_CLÉ_API_ICI"


def load_doc(folder_path):
    """
    Lit tous les fichiers PDF et TXT d'un dossier spécifique et retourne leur contenu
    sous forme d'une seule chaîne de caractères.
    """
    full_text = ""
    try:
        for filename in os.listdir(folder_path):
            file_path = os.path.join(folder_path, filename)

            if os.path.isfile(file_path):
                if filename.lower().endswith(".pdf"):
                    reader = PdfReader(file_path)
                    for page in reader.pages:
                        text = page.extract_text()
                        if text:
                            full_text += text + "\n"
                elif filename.lower().endswith(".txt"):
                    with open(file_path, "r", encoding="utf-8") as f:
                        full_text += f.read() + "\n"
    except Exception as e:
        print(f"Erreur lors du chargement des documents depuis {folder_path} : {e}")
    return full_text

# NOTE : La fonction de split est améliorée pour utiliser une méthode plus robuste de LangChain
def split_text_into_chunks(long_text):
    """
    Découpe un long texte en chunks plus petits en utilisant une méthode de LangChain.
    RecursiveCharacterTextSplitter est souvent recommandé car il essaie de couper
    sur des séparateurs logiques (paragraphes, phrases, etc.) avant de couper brutalement.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,  # La taille de chaque chunk en caractères
        chunk_overlap=100, # Le nombre de caractères de chevauchement entre les chunks
        length_function=len
    )
    chunks = text_splitter.split_text(long_text)
    return chunks

# --- FONCTION DE CRÉATION DE BASE DE DONNÉES VECTORIELLES ---
def create_vector_store(chunks, embedding_model, db_path):
    """
    Crée et sauvegarde une base de données vectorielle Chroma à partir des chunks de texte.
    
    Args:
        chunks (list): La liste des morceaux de texte.
        embedding_model: Le modèle utilisé pour transformer le texte en vecteurs.
        db_path (str): Le chemin où sauvegarder la base de données vectorielle.
    """
    try:
        # On utilise Chroma pour stocker les vecteurs
        db = Chroma.from_texts(chunks, embedding_model, persist_directory=db_path)
        
        print(f"Sauvegarde de la base de données vectorielle à l'emplacement : {db_path}")
        print("Base de données vectorielle créée et sauvegardée avec succès !")
    except Exception as e:
        print(f"Une erreur est survenue lors de la création du vector store : {e}")


if __name__ == "__main__":
    # --- POINT DE COURS : CONFIGURATION DE L'INGESTION ---
    # On définit ici les "jobs" d'ingestion à réaliser.
    # Pour chaque agent (RH, TECH), on spécifie :
    # - Le dossier où se trouvent ses documents sources.
    # - Le dossier où sa base de données RAG doit être sauvegardée.
    # Cette structure rend le script facilement extensible. Pour ajouter un nouvel agent "LEGAL",
    # il suffirait d'ajouter une nouvelle entrée dans ce dictionnaire.
    ingestion_jobs = {

        "MATHS_COLLEGE": {
            "source_path": "data_source/maths_college",
            "db_path": "vector_stores/maths_college_db"
        },

        "MATHS_LYCEE": {
            "source_path": "data_source/maths_lycee",
            "db_path": "vector_stores/maths_lycee_db"
        },

        "PHYSIQUE_LYCEE": {
            "source_path": "data_source/physique_lycee",
            "db_path": "vector_stores/physique_lycee_db"
        },

        "INFORMATIQUE_LYCEE": {
            "source_path": "data_source/informatique_lycee",
            "db_path": "vector_stores/informatique_lycee_db"
        }, 
        "TEST_AGENT": {
            "source_path": "data_source/test",
            "db_path": "vector_stores/test_db"
        }

    }
    
    # On initialise le modèle d'embedding avec HuggingFace
    # Utilisation du modèle all-MiniLM-L6-v2 qui est très léger
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    # On boucle sur chaque job d'ingestion défini
    for agent_name, config in ingestion_jobs.items():
        print(f"\n{'='*50}")
        print(f"Début du processus d'ingestion pour l'agent : {agent_name}")
        print(f"{'='*50}")

        # 1. Charger tous les documents du dossier source
        print(f"Chargement des documents depuis : {config['source_path']}...")
        documents = load_doc(config['source_path'])
        
        if not documents:
            print(f"Aucun document trouvé ou erreur de chargement pour {agent_name}. Passage au suivant.")
            continue

        # 2. Découper le texte en chunks
        print("Découpage des documents en chunks...")
        chunks = split_text_into_chunks(documents)
        print(f"{len(chunks)} chunks ont été créés.")

        # 3. Créer et sauvegarder le Vector Store
        create_vector_store(chunks, embeddings, config['db_path'])

    print(f"\n{'='*50}")
    print("Processus d'ingestion terminé pour tous les agents.")
    print(f"{'='*50}")