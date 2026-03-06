# src/orchestrator.py

# --- Point de Cours : Le Rôle de l'Orchestrateur (Version Simplifiée) ---
# Dans cette version, l'orchestrateur est un composant central qui gère le flux de la requête.
# Son rôle est de décomposer un problème et d'assigner les sous-tâches aux outils ou agents appropriés.
# Ici, sa tâche est de "router" la question de l'utilisateur vers l'agent *spécifié par l'ID du widget*.


from agents_config import AGENTS_CONFIG
from langchain_huggingface import HuggingFaceEmbeddings
import chromadb
from chromadb.utils import embedding_functions
from langchain_chroma import Chroma
from langchain_community.llms import GPT4All
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

import os

# Pensez à configurer votre clé API OpenAI
# os.environ["OPENAI_API_KEY"] = "VOTRE_CLÉ_API_ICI"

class Orchestrator:
    agent_name = "test1"
    def __init__(self, agents_config):
        """
        Initialise l'orchestrateur avec la configuration des agents.
        """
        self.agents_config = agents_config
        # Initialisation du LLM qui servira uniquement pour la génération de réponse (RAG).
        # Utilisation de ChatOpenAI (gpt-3.5-turbo) pour éviter les problèmes de mémoire locale
        # Assurez-vous que la variable d'environnement OPENAI_API_KEY est définie
        self.llm = GPT4All(model="orca-mini-3b-gguf2-q4_0.gguf", allow_download=True, 
            verbose=True)

    def process_query(self, agent_name: str, user_query: str):
        """
        Le processus complet : sélection de l'agent (externe), interrogation de la base RAG, et génération de la réponse.
        """
        print(f"1. Agent sélectionné (via widget/ID) : {agent_name}")
        
        if agent_name not in self.agents_config:
            print(f"Erreur : L'agent '{agent_name}' n'est pas configuré.")
            return "Désolé, je ne peux pas traiter cette demande. L'agent spécifié n'existe pas."

        agent_info = self.agents_config[agent_name]

        # 2. Charger la base de connaissances (Vector Store) de l'agent choisi
        print("2. Chargement de la base de connaissances de l'agent...")
        vector_store_path = agent_info["vector_store_path"]
        
        if not os.path.exists(vector_store_path):
            print(f"Erreur : Le vector store pour l'agent {agent_name} n'existe pas à l'emplacement : {vector_store_path}")
            print("Veuillez d'abord exécuter le script 'ingestion.py' pour le créer.")
            return f"Désolé, la base de connaissances pour l'agent {agent_name} n'est pas disponible. Veuillez contacter l'administrateur."

        # On utilise OpenAIEmbeddings pour transformer le texte en vecteurs.
        # Il est CRUCIAL d'utiliser le même modèle d'embedding pour l'indexation (ingestion.py)
        # et pour la recherche (ici).
        # Utilisation de HuggingFaceEmbeddings
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        vector_store = Chroma(persist_directory=vector_store_path, embedding_function=embeddings)
        retriever = vector_store.as_retriever(search_kwargs={'k': 3}) # On récupère les 3 chunks les plus pertinents

        # 3. Construire la chaîne de RAG pour la génération de la réponse
        print("3. Construction de la chaîne RAG et génération de la réponse...")

        # Le prompt template pour la génération de la réponse finale.
        # Il inclut des placeholders pour le "contexte" (les documents récupérés) et la "question".
        rag_prompt_template = f"""{agent_info['system_prompt']}

        Contexte fourni :
        {{context}}

        Question de l'utilisateur :
        {{question}}

        Réponse : """
        
        rag_prompt = PromptTemplate.from_template(rag_prompt_template)

        # --- Point de Cours : LangChain Expression Language (LCEL) ---
        # La syntaxe avec des "|" (pipes) est le LCEL. C'est une manière déclarative
        # de composer des étapes. La sortie d'une étape devient l'entrée de la suivante.
        # Ici, la chaîne se lit comme suit :
        # - Un dictionnaire avec "context" et "question" est préparé.
        #   - Le "context" est rempli en passant la "question" au `retriever`.
        #   - La "question" est simplement passée telle quelle (`RunnablePassthrough`).
        # - Ce dictionnaire est ensuite passé au `rag_prompt` pour le formater.
        # - Le prompt formaté est envoyé au `llm`.
        # - La sortie du `llm` est parsée pour extraire la chaîne de caractères.
        
        rag_chain = (
            {"context": retriever, "question": RunnablePassthrough()}
            | rag_prompt
            | self.llm
            | StrOutputParser()
        )
        
        # 4. Invoquer la chaîne et obtenir la réponse
        response = rag_chain.invoke(user_query)
        
        print("\n--- Réponse finale ---")
        print(response)
        print("--------------------")
        
        return response

if __name__ == "__main__":
    # Point d'entrée principal pour tester l'orchestrateur
    orchestrator = Orchestrator(AGENTS_CONFIG)
    
    print("\n" + "="*50 + "\n")
    
    # Règle cette question pour qu'elle corresponde au contenu texte de ton fichier test1.txt !
    query_test = "Le sujet de la subjectivité c'est quoi ?" 
    print(f"Traitement de la question TEST_AGENT : '{query_test}'")
    
    orchestrator.process_query("TEST_AGENT", query_test)