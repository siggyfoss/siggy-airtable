import os
import httpx
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Airtable MCP Server")

AIRTABLE_API_KEY = os.environ.get("AIRTABLE_API_KEY", "")
AIRTABLE_BASE_URL = "https://api.airtable.com/v0"

def get_headers():
    return {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }

@mcp.tool()
async def list_bases() -> str:
    """List all Airtable bases accessible with the API key."""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://api.airtable.com/v0/meta/bases",
            headers=get_headers()
        )
        if response.status_code == 200:
            data = response.json()
            bases = data.get("bases", [])
            result = "Available bases:\n"
            for base in bases:
                result += f"- {base['name']} (ID: {base['id']})\n"
            return result
        else:
            return f"Error: {response.status_code} - {response.text}"

@mcp.tool()
async def list_tables(base_id: str) -> str:
    """List all tables in a specific Airtable base.

    Args:
        base_id: The ID of the Airtable base (starts with 'app')
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"https://api.airtable.com/v0/meta/bases/{base_id}/tables",
            headers=get_headers()
        )
        if response.status_code == 200:
            data = response.json()
            tables = data.get("tables", [])
            result = f"Tables in base {base_id}:\n"
            for table in tables:
                result += f"- {table['name']} (ID: {table['id']})\n"
                if table.get('fields'):
                    result += f"  Fields: {', '.join(f['name'] for f in table['fields'][:5])}"
                    if len(table['fields']) > 5:
                        result += f" (+{len(table['fields'])-5} more)"
                    result += "\n"
            return result
        else:
            return f"Error: {response.status_code} - {response.text}"

@mcp.tool()
async def get_records(base_id: str, table_name: str, max_records: int = 100) -> str:
    """Get records from an Airtable table.

    Args:
        base_id: The ID of the Airtable base (starts with 'app')
        table_name: The name of the table
        max_records: Maximum number of records to return (default 100)
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{AIRTABLE_BASE_URL}/{base_id}/{table_name}",
            headers=get_headers(),
            params={"maxRecords": max_records}
        )
        if response.status_code == 200:
            data = response.json()
            records = data.get("records", [])
            result = f"Found {len(records)} records in {table_name}:\n\n"
            for record in records[:20]:  # Limit display to 20
                result += f"Record ID: {record['id']}\n"
                fields = record.get('fields', {})
                for key, value in fields.items():
                    result += f"  {key}: {value}\n"
                result += "\n"
            if len(records) > 20:
                result += f"... and {len(records) - 20} more records\n"
            return result
        else:
            return f"Error: {response.status_code} - {response.text}"

@mcp.tool()
async def create_record(base_id: str, table_name: str, fields: dict) -> str:
    """Create a new record in an Airtable table.

    Args:
        base_id: The ID of the Airtable base (starts with 'app')
        table_name: The name of the table
        fields: Dictionary of field names and values
    """
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AIRTABLE_BASE_URL}/{base_id}/{table_name}",
            headers=get_headers(),
            json={"fields": fields}
        )
        if response.status_code == 200:
            data = response.json()
            return f"Created record with ID: {data['id']}\nFields: {data.get('fields', {})}"
        else:
            return f"Error: {response.status_code} - {response.text}"

@mcp.tool()
async def update_record(base_id: str, table_name: str, record_id: str, fields: dict) -> str:
    """Update an existing record in an Airtable table.

    Args:
        base_id: The ID of the Airtable base (starts with 'app')
        table_name: The name of the table
        record_id: The ID of the record to update (starts with 'rec')
        fields: Dictionary of field names and values to update
    """
    async with httpx.AsyncClient() as client:
        response = await client.patch(
            f"{AIRTABLE_BASE_URL}/{base_id}/{table_name}/{record_id}",
            headers=get_headers(),
            json={"fields": fields}
        )
        if response.status_code == 200:
            data = response.json()
            return f"Updated record {record_id}\nNew fields: {data.get('fields', {})}"
        else:
            return f"Error: {response.status_code} - {response.text}"

@mcp.tool()
async def delete_record(base_id: str, table_name: str, record_id: str) -> str:
    """Delete a record from an Airtable table.

    Args:
        base_id: The ID of the Airtable base (starts with 'app')
        table_name: The name of the table
        record_id: The ID of the record to delete (starts with 'rec')
    """
    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{AIRTABLE_BASE_URL}/{base_id}/{table_name}/{record_id}",
            headers=get_headers()
        )
        if response.status_code == 200:
            return f"Successfully deleted record {record_id}"
        else:
            return f"Error: {response.status_code} - {response.text}"

@mcp.tool()
async def search_records(base_id: str, table_name: str, field_name: str, search_value: str) -> str:
    """Search for records in an Airtable table where a field contains a value.

    Args:
        base_id: The ID of the Airtable base (starts with 'app')
        table_name: The name of the table
        field_name: The name of the field to search
        search_value: The value to search for
    """
    formula = f"FIND('{search_value}', {{{field_name}}})"
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{AIRTABLE_BASE_URL}/{base_id}/{table_name}",
            headers=get_headers(),
            params={"filterByFormula": formula}
        )
        if response.status_code == 200:
            data = response.json()
            records = data.get("records", [])
            result = f"Found {len(records)} matching records:\n\n"
            for record in records[:20]:
                result += f"Record ID: {record['id']}\n"
                fields = record.get('fields', {})
                for key, value in fields.items():
                    result += f"  {key}: {value}\n"
                result += "\n"
            return result
        else:
            return f"Error: {response.status_code} - {response.text}"

if __name__ == "__main__":
    import uvicorn
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 8080))

    # Run with SSE transport
    mcp.run(transport="sse", host=host, port=port)
