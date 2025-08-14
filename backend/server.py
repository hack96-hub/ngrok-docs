from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import os
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import List, Optional
import json
import uuid
import asyncio
import zipfile
import io
from datetime import datetime
from emergentintegrations.llm.chat import LlmChat, UserMessage
from motor.motor_asyncio import AsyncIOMotorClient
import uvicorn

# Load environment variables
load_dotenv()

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB client
client = AsyncIOMotorClient(os.getenv("MONGO_URL"))
db = client[os.getenv("DB_NAME")]
projects_collection = db["projects"]

# Request models
class CodeGenerationRequest(BaseModel):
    prompt: str
    project_name: Optional[str] = None

class Project(BaseModel):
    id: str
    name: str
    prompt: str
    generated_code: dict
    created_at: str
    updated_at: str

# Initialize LLM Chat
def get_llm_chat():
    return LlmChat(
        api_key=os.getenv("EMERGENT_LLM_KEY"),
        session_id=str(uuid.uuid4()),
        system_message="""Tu es un expert développeur full-stack qui génère du code d'application web complet et fonctionnel. 

Quand l'utilisateur décrit une application, tu dois générer:
1. Un fichier HTML complet avec structure sémantique
2. Un fichier CSS moderne avec animations et responsive design
3. Un fichier JavaScript avec toute la fonctionnalité nécessaire

Règles importantes:
- Génère TOUJOURS du code fonctionnel et complet
- Utilise des techniques modernes (CSS Grid, Flexbox, ES6+)
- Ajoute des animations et micro-interactions
- Assure-toi que le code est responsive
- Inclus des commentaires explicatifs
- Utilise des noms de classes et variables descriptifs
- Ajoute de vraies fonctionnalités, pas juste du texte placeholder

Format de réponse OBLIGATOIRE:
```json
{
  "html": "code HTML complet ici",
  "css": "code CSS complet ici", 
  "javascript": "code JavaScript complet ici"
}
```

Exemple d'application simple - une todo list:
- HTML avec formulaire et liste
- CSS avec animations pour ajout/suppression
- JavaScript avec localStorage et gestion d'événements

Ne génère QUE le JSON, rien d'autre."""
    ).with_model("openai", "gpt-4o-mini")

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "Code Generator API is running"}

@app.post("/api/generate-code")
async def generate_code(request: CodeGenerationRequest):
    try:
        # Generate code using LLM
        chat = get_llm_chat()
        user_message = UserMessage(text=request.prompt)
        
        response = await chat.send_message(user_message)
        
        # Parse the JSON response
        try:
            # Clean the response to extract JSON
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            generated_code = json.loads(response_text.strip())
            
            # Validate that we have the required fields
            if not all(key in generated_code for key in ["html", "css", "javascript"]):
                raise ValueError("Missing required code files")
                
        except (json.JSONDecodeError, ValueError) as e:
            # Fallback: create a simple structure if parsing fails
            generated_code = {
                "html": f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Application Générée</title>
    <link rel="stylesheet" href="styles.css">
</head>
<body>
    <div class="container">
        <h1>Application: {request.project_name or 'Mon App'}</h1>
        <p>Basé sur le prompt: {request.prompt}</p>
        <div id="app-content">
            <!-- L'application sera construite ici -->
        </div>
    </div>
    <script src="script.js"></script>
</body>
</html>""",
                "css": """* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Arial', sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
}

.container {
    background: rgba(255, 255, 255, 0.95);
    padding: 2rem;
    border-radius: 15px;
    box-shadow: 0 15px 35px rgba(0, 0, 0, 0.1);
    text-align: center;
    max-width: 600px;
    width: 90%;
}

h1 {
    color: #333;
    margin-bottom: 1rem;
}""",
                "javascript": """console.log('Application générée démarrée');

document.addEventListener('DOMContentLoaded', function() {
    const appContent = document.getElementById('app-content');
    appContent.innerHTML = '<p>Votre application est maintenant active!</p>';
});"""
            }
        
        # Create project entry
        project = {
            "id": str(uuid.uuid4()),
            "name": request.project_name or f"Projet {datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "prompt": request.prompt,
            "generated_code": generated_code,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        # Save to database
        await projects_collection.insert_one(project)
        
        # Remove MongoDB _id field for JSON serialization
        project.pop('_id', None)
        
        return {
            "success": True,
            "project": project,
            "generated_code": generated_code
        }
        
    except Exception as e:
        print(f"Error generating code: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erreur lors de la génération: {str(e)}")

@app.get("/api/projects")
async def get_projects():
    try:
        projects = await projects_collection.find().to_list(100)
        # Remove MongoDB _id fields for JSON serialization
        for project in projects:
            project.pop('_id', None)
        return {"success": True, "projects": projects}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/projects/{project_id}")
async def get_project(project_id: str):
    try:
        project = await projects_collection.find_one({"id": project_id})
        if not project:
            raise HTTPException(status_code=404, detail="Projet non trouvé")
        # Remove MongoDB _id field for JSON serialization
        project.pop('_id', None)
        return {"success": True, "project": project}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/projects/{project_id}/download")
async def download_project(project_id: str):
    try:
        project = await projects_collection.find_one({"id": project_id})
        if not project:
            raise HTTPException(status_code=404, detail="Projet non trouvé")
        
        # Create ZIP file in memory
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            # Add HTML file
            zip_file.writestr("index.html", project["generated_code"]["html"])
            
            # Add CSS file
            zip_file.writestr("styles.css", project["generated_code"]["css"])
            
            # Add JavaScript file
            zip_file.writestr("script.js", project["generated_code"]["javascript"])
            
            # Add README
            readme_content = f"""# {project['name']}

## Description
{project['prompt']}

## Fichiers générés
- index.html: Structure principale de l'application
- styles.css: Styles et animations
- script.js: Logique et interactions

## Comment utiliser
1. Ouvrez index.html dans votre navigateur
2. L'application est prête à être utilisée!

Généré le: {project['created_at']}
"""
            zip_file.writestr("README.md", readme_content)
        
        zip_buffer.seek(0)
        
        # Return the ZIP file
        return StreamingResponse(
            io.BytesIO(zip_buffer.read()),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename={project['name']}.zip"}
        )
        
    except Exception as e:
        print(f"Error downloading project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8001, reload=True)