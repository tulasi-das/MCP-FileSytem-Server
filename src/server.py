"""
MCP File System Server
Provides file and folder operations through the Model Context Protocol
"""

import os
import json
import shutil
from pathlib import Path
from typing import Any, Sequence
import logging

from mcp.server import Server
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)
from pydantic import AnyUrl

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("filesystem-server")

# Initialize MCP server
app = Server("filesystem-server")

# Base directory for operations (configure this for your needs)
BASE_DIR = Path.home() / "mcp_workspace"
BASE_DIR.mkdir(exist_ok=True)


def get_safe_path(path_str: str) -> Path:
    """Ensure path is within BASE_DIR to prevent directory traversal attacks."""
    requested_path = BASE_DIR / path_str
    resolved_path = requested_path.resolve()
    
    if not str(resolved_path).startswith(str(BASE_DIR.resolve())):
        raise ValueError(f"Access denied: Path outside base directory")
    
    return resolved_path


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available file system tools."""
    logger.info("📋 MCP CLIENT requested list of available tools")
    return [
        Tool(
            name="read_file",
            description="Read contents of a file",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file relative to base directory"
                    }
                },
                "required": ["path"]
            }
        ),
        Tool(
            name="write_file",
            description="Write content to a file (creates or overwrites)",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file relative to base directory"
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file"
                    }
                },
                "required": ["path", "content"]
            }
        ),
        Tool(
            name="delete_file",
            description="Delete a file",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file relative to base directory"
                    }
                },
                "required": ["path"]
            }
        ),
        Tool(
            name="list_directory",
            description="List contents of a directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the directory relative to base directory (empty for root)",
                        "default": ""
                    }
                }
            }
        ),
        Tool(
            name="create_directory",
            description="Create a new directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the directory to create"
                    }
                },
                "required": ["path"]
            }
        ),
        Tool(
            name="delete_directory",
            description="Delete a directory and its contents",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the directory to delete"
                    }
                },
                "required": ["path"]
            }
        ),
        Tool(
            name="move_item",
            description="Move or rename a file or directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Source path"
                    },
                    "destination": {
                        "type": "string",
                        "description": "Destination path"
                    }
                },
                "required": ["source", "destination"]
            }
        ),
        Tool(
            name="get_file_info",
            description="Get information about a file or directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    }
                },
                "required": ["path"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
    """Handle tool calls for file system operations."""
    
    # Log that the server has been called from MCP client
    logger.info("=" * 60)
    logger.info("🔔 MCP SERVER CALLED FROM CLIENT")
    logger.info(f"Tool: {name}")
    logger.info(f"Arguments: {json.dumps(arguments, indent=2)}")
    logger.info("=" * 60)
    
    try:
        if name == "read_file":
            path = get_safe_path(arguments["path"])
            
            if not path.exists():
                return [TextContent(type="text", text=f"Error: File not found: {arguments['path']}")]
            
            if not path.is_file():
                return [TextContent(type="text", text=f"Error: Path is not a file: {arguments['path']}")]
            
            content = path.read_text(encoding="utf-8")
            logger.info(f"✅ Successfully read file: {arguments['path']} ({len(content)} chars)")
            return [TextContent(type="text", text=content)]
        
        elif name == "write_file":
            path = get_safe_path(arguments["path"])
            content = arguments["content"]
            
            # Create parent directories if they don't exist
            path.parent.mkdir(parents=True, exist_ok=True)
            
            path.write_text(content, encoding="utf-8")
            logger.info(f"✅ Successfully wrote to file: {arguments['path']} ({len(content)} chars)")
            return [TextContent(type="text", text=f"Successfully wrote to {arguments['path']}")]
        
        elif name == "delete_file":
            path = get_safe_path(arguments["path"])
            
            if not path.exists():
                return [TextContent(type="text", text=f"Error: File not found: {arguments['path']}")]
            
            if not path.is_file():
                return [TextContent(type="text", text=f"Error: Path is not a file: {arguments['path']}")]
            
            path.unlink()
            return [TextContent(type="text", text=f"Successfully deleted {arguments['path']}")]
        
        elif name == "list_directory":
            dir_path = arguments.get("path", "")
            path = get_safe_path(dir_path) if dir_path else BASE_DIR
            
            if not path.exists():
                return [TextContent(type="text", text=f"Error: Directory not found: {dir_path}")]
            
            if not path.is_dir():
                return [TextContent(type="text", text=f"Error: Path is not a directory: {dir_path}")]
            
            items = []
            for item in sorted(path.iterdir()):
                item_type = "dir" if item.is_dir() else "file"
                relative_path = item.relative_to(BASE_DIR)
                items.append(f"[{item_type}] {relative_path}")
            
            result = "\n".join(items) if items else "Directory is empty"
            return [TextContent(type="text", text=result)]
        
        elif name == "create_directory":
            path = get_safe_path(arguments["path"])
            path.mkdir(parents=True, exist_ok=True)
            return [TextContent(type="text", text=f"Successfully created directory {arguments['path']}")]
        
        elif name == "delete_directory":
            path = get_safe_path(arguments["path"])
            
            if not path.exists():
                return [TextContent(type="text", text=f"Error: Directory not found: {arguments['path']}")]
            
            if not path.is_dir():
                return [TextContent(type="text", text=f"Error: Path is not a directory: {arguments['path']}")]
            
            shutil.rmtree(path)
            return [TextContent(type="text", text=f"Successfully deleted directory {arguments['path']}")]
        
        elif name == "move_item":
            source = get_safe_path(arguments["source"])
            dest = get_safe_path(arguments["destination"])
            
            if not source.exists():
                return [TextContent(type="text", text=f"Error: Source not found: {arguments['source']}")]
            
            # Create parent directory of destination if needed
            dest.parent.mkdir(parents=True, exist_ok=True)
            
            shutil.move(str(source), str(dest))
            return [TextContent(type="text", text=f"Successfully moved {arguments['source']} to {arguments['destination']}")]
        
        elif name == "get_file_info":
            path = get_safe_path(arguments["path"])
            
            if not path.exists():
                return [TextContent(type="text", text=f"Error: Path not found: {arguments['path']}")]
            
            stat = path.stat()
            info = {
                "name": path.name,
                "path": str(path.relative_to(BASE_DIR)),
                "type": "directory" if path.is_dir() else "file",
                "size": stat.st_size if path.is_file() else None,
                "created": stat.st_ctime,
                "modified": stat.st_mtime,
            }
            
            return [TextContent(type="text", text=json.dumps(info, indent=2))]
        
        else:
            return [TextContent(type="text", text=f"Error: Unknown tool: {name}")]
    
    except ValueError as e:
        return [TextContent(type="text", text=f"Security Error: {str(e)}")]
    except Exception as e:
        logger.error(f"Error executing {name}: {e}", exc_info=True)
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def main():
    """Run the MCP server."""
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        logger.info(f"MCP File System Server starting with base directory: {BASE_DIR}")
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())