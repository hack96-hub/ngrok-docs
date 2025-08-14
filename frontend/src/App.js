import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Textarea } from './components/ui/textarea';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Badge } from './components/ui/badge';
import { Progress } from './components/ui/progress';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './components/ui/dialog';
import { Toast } from './components/ui/toast';
import { 
  Code, 
  Download, 
  Smartphone, 
  Tablet, 
  Monitor, 
  Sparkles, 
  History,
  Eye,
  FileCode,
  Palette,
  Settings,
  Play,
  Save,
  Share2,
  Zap
} from 'lucide-react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

function App() {
  const [prompt, setPrompt] = useState('');
  const [projectName, setProjectName] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedCode, setGeneratedCode] = useState(null);
  const [currentProject, setCurrentProject] = useState(null);
  const [projects, setProjects] = useState([]);
  const [previewDevice, setPreviewDevice] = useState('desktop');
  const [showPreview, setShowPreview] = useState(false);
  const [activeTab, setActiveTab] = useState('html');
  const [progress, setProgress] = useState(0);
  const [showToast, setShowToast] = useState(false);
  const [toastMessage, setToastMessage] = useState('');

  useEffect(() => {
    loadProjects();
  }, []);

  const showNotification = (message) => {
    setToastMessage(message);
    setShowToast(true);
    setTimeout(() => setShowToast(false), 3000);
  };

  const loadProjects = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/projects`);
      setProjects(response.data.projects || []);
    } catch (error) {
      console.error('Erreur lors du chargement des projets:', error);
    }
  };

  const generateCode = async () => {
    if (!prompt.trim()) {
      showNotification('Veuillez saisir une description de votre application');
      return;
    }

    setIsGenerating(true);
    setProgress(0);
    
    // Simulate progress
    const progressInterval = setInterval(() => {
      setProgress(prev => prev < 90 ? prev + 10 : prev);
    }, 200);

    try {
      const response = await axios.post(`${BACKEND_URL}/api/generate-code`, {
        prompt: prompt.trim(),
        project_name: projectName.trim() || null
      });

      clearInterval(progressInterval);
      setProgress(100);

      if (response.data.success) {
        setGeneratedCode(response.data.generated_code);
        setCurrentProject(response.data.project);
        setShowPreview(true);
        showNotification('Code généré avec succès! 🎉');
        await loadProjects();
      }
    } catch (error) {
      clearInterval(progressInterval);
      console.error('Erreur génération:', error);
      showNotification('Erreur lors de la génération du code');
    } finally {
      setIsGenerating(false);
      setTimeout(() => setProgress(0), 1000);
    }
  };

  const downloadProject = async (projectId) => {
    try {
      const response = await axios.post(`${BACKEND_URL}/api/projects/${projectId}/download`, {}, {
        responseType: 'blob'
      });
      
      const blob = new Blob([response.data], { type: 'application/zip' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${currentProject?.name || 'projet'}.zip`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
      
      showNotification('Projet téléchargé! 📦');
    } catch (error) {
      console.error('Erreur téléchargement:', error);
      showNotification('Erreur lors du téléchargement');
    }
  };

  const getPreviewHTML = () => {
    if (!generatedCode) return '';
    
    return `
      <!DOCTYPE html>
      <html lang="fr">
      <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Preview</title>
        <style>${generatedCode.css}</style>
      </head>
      <body>
        ${generatedCode.html}
        <script>${generatedCode.javascript}</script>
      </body>
      </html>
    `;
  };

  const getDeviceClass = () => {
    switch(previewDevice) {
      case 'mobile': return 'preview-mobile';
      case 'tablet': return 'preview-tablet';
      default: return 'preview-desktop';
    }
  };

  const examplePrompts = [
    "Une application de todo list interactive avec animations",
    "Un générateur de mots de passe sécurisé",
    "Une calculatrice scientifique moderne",
    "Un jeu de memory avec cartes animées",
    "Un convertisseur d'unités multi-fonctions"
  ];

  return (
    <div className="app-container">
      {/* Toast Notification */}
      {showToast && (
        <div className="toast-notification">
          <Sparkles className="w-4 h-4" />
          {toastMessage}
        </div>
      )}

      {/* Header */}
      <header className="app-header">
        <div className="header-content">
          <div className="logo-section">
            <div className="logo-icon">
              <Code className="w-8 h-8" />
            </div>
            <h1 className="app-title">CodeGen AI</h1>
            <Badge className="version-badge">v2.0</Badge>
          </div>
          
          <div className="header-actions">
            <Button variant="ghost" size="sm" onClick={loadProjects}>
              <History className="w-4 h-4 mr-2" />
              Historique
            </Button>
          </div>
        </div>
      </header>

      <main className="main-content">
        {!showPreview ? (
          /* Generation Interface */
          <div className="generation-interface">
            <div className="hero-section">
              <h2 className="hero-title">
                Créez des applications web
                <span className="gradient-text"> en quelques mots</span>
              </h2>
              <p className="hero-description">
                Décrivez simplement votre idée et notre IA générera une application web complète et fonctionnelle
              </p>
            </div>

            <Card className="generation-card">
              <CardHeader>
                <CardTitle className="card-title">
                  <Zap className="w-5 h-5" />
                  Nouvelle Application
                </CardTitle>
                <CardDescription>
                  Décrivez votre application et laissez l'IA faire le reste
                </CardDescription>
              </CardHeader>
              
              <CardContent className="generation-content">
                <div className="form-group">
                  <label className="form-label">Nom du projet (optionnel)</label>
                  <Input
                    placeholder="Mon Super Projet"
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                    className="project-name-input"
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Description de l'application</label>
                  <Textarea
                    placeholder="Ex: Une application de gestion de tâches avec drag & drop, notifications, et thème sombre/clair..."
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    className="prompt-textarea"
                    rows={4}
                  />
                  
                  <div className="example-prompts">
                    <p className="examples-title">💡 Exemples d'applications:</p>
                    <div className="examples-grid">
                      {examplePrompts.map((example, index) => (
                        <button
                          key={index}
                          className="example-prompt"
                          onClick={() => setPrompt(example)}
                        >
                          {example}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                {isGenerating && (
                  <div className="progress-section">
                    <div className="progress-header">
                      <span className="progress-text">Génération en cours...</span>
                      <span className="progress-percentage">{progress}%</span>
                    </div>
                    <Progress value={progress} className="progress-bar" />
                  </div>
                )}

                <Button 
                  onClick={generateCode} 
                  disabled={isGenerating}
                  className="generate-button"
                  size="lg"
                >
                  {isGenerating ? (
                    <>
                      <Settings className="w-4 h-4 mr-2 animate-spin" />
                      Génération...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4 mr-2" />
                      Générer l'Application
                    </>
                  )}
                </Button>
              </CardContent>
            </Card>

            {/* Recent Projects */}
            {projects.length > 0 && (
              <Card className="projects-card">
                <CardHeader>
                  <CardTitle className="card-title">
                    <History className="w-5 h-5" />
                    Projets Récents
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="projects-grid">
                    {projects.slice(0, 6).map((project) => (
                      <div key={project.id} className="project-item">
                        <div className="project-info">
                          <h4 className="project-name">{project.name}</h4>
                          <p className="project-prompt">{project.prompt.slice(0, 60)}...</p>
                          <span className="project-date">
                            {new Date(project.created_at).toLocaleDateString()}
                          </span>
                        </div>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setGeneratedCode(project.generated_code);
                            setCurrentProject(project);
                            setShowPreview(true);
                          }}
                        >
                          <Eye className="w-4 h-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        ) : (
          /* Preview Interface */
          <div className="preview-interface">
            <div className="preview-header">
              <div className="preview-title-section">
                <h2 className="preview-title">{currentProject?.name}</h2>
                <Badge variant="secondary" className="preview-badge">
                  <FileCode className="w-3 h-3 mr-1" />
                  Application générée
                </Badge>
              </div>
              
              <div className="preview-actions">
                <div className="device-selector">
                  <Button
                    variant={previewDevice === 'mobile' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setPreviewDevice('mobile')}
                  >
                    <Smartphone className="w-4 h-4" />
                  </Button>
                  <Button
                    variant={previewDevice === 'tablet' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setPreviewDevice('tablet')}
                  >
                    <Tablet className="w-4 h-4" />
                  </Button>
                  <Button
                    variant={previewDevice === 'desktop' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setPreviewDevice('desktop')}
                  >
                    <Monitor className="w-4 h-4" />
                  </Button>
                </div>
                
                <Button 
                  onClick={() => downloadProject(currentProject?.id)}
                  className="download-button"
                >
                  <Download className="w-4 h-4 mr-2" />
                  Télécharger ZIP
                </Button>
                
                <Button 
                  variant="outline" 
                  onClick={() => setShowPreview(false)}
                >
                  Nouveau Projet
                </Button>
              </div>
            </div>

            <div className="preview-content">
              <Tabs value={activeTab} onValueChange={setActiveTab} className="preview-tabs">
                <TabsList className="tabs-list">
                  <TabsTrigger value="preview" className="tab-trigger">
                    <Eye className="w-4 h-4 mr-2" />
                    Aperçu
                  </TabsTrigger>
                  <TabsTrigger value="html" className="tab-trigger">
                    <FileCode className="w-4 h-4 mr-2" />
                    HTML
                  </TabsTrigger>
                  <TabsTrigger value="css" className="tab-trigger">
                    <Palette className="w-4 h-4 mr-2" />
                    CSS
                  </TabsTrigger>
                  <TabsTrigger value="javascript" className="tab-trigger">
                    <Play className="w-4 h-4 mr-2" />
                    JavaScript
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="preview" className="tab-content">
                  <div className={`preview-container ${getDeviceClass()}`}>
                    <div className="preview-frame">
                      <iframe
                        srcDoc={getPreviewHTML()}
                        title="Preview"
                        className="preview-iframe"
                        sandbox="allow-scripts allow-same-origin"
                      />
                    </div>
                  </div>
                </TabsContent>

                <TabsContent value="html" className="tab-content">
                  <div className="code-container">
                    <pre className="code-block">
                      <code>{generatedCode?.html}</code>
                    </pre>
                  </div>
                </TabsContent>

                <TabsContent value="css" className="tab-content">
                  <div className="code-container">
                    <pre className="code-block">
                      <code>{generatedCode?.css}</code>
                    </pre>
                  </div>
                </TabsContent>

                <TabsContent value="javascript" className="tab-content">
                  <div className="code-container">
                    <pre className="code-block">
                      <code>{generatedCode?.javascript}</code>
                    </pre>
                  </div>
                </TabsContent>
              </Tabs>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;