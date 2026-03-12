class AgentConnectionException(Exception):
    """Excepción cuando no se puede conectar con el agente IA local"""
    def __init__(self, detail: str = "No se pudo conectar con el agente IA local. Verifica que Ollama esté ejecutándose."):
        self.detail = detail
        self.status_code = 503
        super().__init__(self.detail)


class AgentProcessingException(Exception):
    """Excepción cuando el agente IA falla al procesar una solicitud"""
    def __init__(self, detail: str = "Error al procesar la solicitud del agente IA"):
        self.detail = detail
        self.status_code = 500
        super().__init__(self.detail)


class MCPToolNotFoundException(Exception):
    """Excepción cuando una herramienta MCP no existe"""
    def __init__(self, detail: str = "La herramienta MCP solicitada no existe"):
        self.detail = detail
        self.status_code = 404
        super().__init__(self.detail)


class MCPResourceNotFoundException(Exception):
    """Excepción cuando un recurso MCP no existe"""
    def __init__(self, detail: str = "El recurso MCP solicitado no existe"):
        self.detail = detail
        self.status_code = 404
        super().__init__(self.detail)


class MCPPromptNotFoundException(Exception):
    """Excepción cuando un prompt MCP no existe"""
    def __init__(self, detail: str = "El prompt MCP solicitado no existe"):
        self.detail = detail
        self.status_code = 404
        super().__init__(self.detail)
