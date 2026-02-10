import discord
from discord import app_commands
from discord.ext import commands
import json
import aiohttp
from datetime import datetime
from config import BOT_TOKEN, GITHUB_TOKEN, GITHUB_RAW_URL, GITHUB_API_URL
import os

# Bot setup
intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


# ==========================================
# [ LOAD LICENSES.JSON FROM GITHUB ]
# ==========================================
async def load_licenses_json():
    async with aiohttp.ClientSession() as session:
        async with session.get(GITHUB_RAW_URL) as response:
            if response.status == 200:
                text = await response.text()
                return json.loads(text)
            else:
                print(f"Failed to load licenses.json: {response.status}")
                return None


# ==========================================
# [ UPDATE LICENSES.JSON ON GITHUB ]
# ==========================================
async def update_licenses_json(new_data):
    """
    Update licenses.json on GitHub using GitHub API
    Requires a Personal Access Token with repo permissions
    """
    async with aiohttp.ClientSession() as session:
        # First, get the current file SHA (required for update)
        headers = {
            "Authorization": f"token {GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json"
        }
        
        async with session.get(GITHUB_API_URL, headers=headers) as response:
            if response.status != 200:
                print(f"Failed to get current file: {response.status}")
                return False
            
            current_file = await response.json()
            current_sha = current_file["sha"]
        
        # Prepare update payload
        import base64
        content_bytes = json.dumps(new_data, indent=2).encode('utf-8')
        content_b64 = base64.b64encode(content_bytes).decode('utf-8')
        
        payload = {
            "message": "Update league webhook channels via Panzuro Bot",
            "content": content_b64,
            "sha": current_sha
        }
        
        # Update the file
        async with session.put(GITHUB_API_URL, headers=headers, json=payload) as response:
            if response.status == 200:
                print("✅ licenses.json updated successfully on GitHub")
                return True
            else:
                print(f"❌ Failed to update licenses.json: {response.status}")
                return False


# ==========================================
# [ BOT READY EVENT ]
# ==========================================
@bot.event
async def on_ready():
    print(f'✅ Panzuro Bot logged in as {bot.user}')
    print(f'✅ Bot ID: {bot.user.id}')
    print(f'✅ Servers: {len(bot.guilds)}')
    try:
        synced = await bot.tree.sync()
        print(f'✅ Synced {len(synced)} slash commands')
    except Exception as e:
        print(f'❌ Failed to sync commands: {e}')


# ==========================================
# [ SLASH COMMAND: /setup ]
# ==========================================
@bot.tree.command(name="setup", description="Configure webhook channels for your league")
@app_commands.describe(
    channel_type="Type of channel (login or alert)",
    channel="The channel to send notifications to"
)
@app_commands.choices(channel_type=[
    app_commands.Choice(name="Login Channel (successful logins)", value="login"),
    app_commands.Choice(name="Alert Channel (cheater detections)", value="alert")
])
async def setup(interaction: discord.Interaction, channel_type: str, channel: discord.TextChannel):
    # Check if user has admin permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need Administrator permissions to use this command!", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    guild_id = str(interaction.guild.id)
    
    # Load current licenses.json
    licenses_data = await load_licenses_json()
    if not licenses_data:
        await interaction.followup.send("❌ Failed to load configuration from GitHub!", ephemeral=True)
        return
    
    # Find the league for this guild
    league_found = False
    for league in licenses_data.get("leagues", []):
        if league.get("discord_guild_id") == guild_id:
            league_found = True
            
            # Update the channel
            if channel_type == "login":
                league["login_channel_id"] = str(channel.id)
                channel_name = "Login Channel"
            else:  # alert
                league["alert_channel_id"] = str(channel.id)
                channel_name = "Alert Channel"
            
            # Save to GitHub
            success = await update_licenses_json(licenses_data)
            
            if success:
                embed = discord.Embed(
                    title="✅ Channel Configured",
                    description=f"{channel_name} has been set to {channel.mention}",
                    color=discord.Color.green()
                )
                embed.add_field(name="League", value=league.get("league_name", "Unknown"), inline=False)
                embed.add_field(name="Guild ID", value=guild_id, inline=True)
                embed.add_field(name="Channel ID", value=channel.id, inline=True)
                embed.set_footer(text="Panzuro Anti-Cheat • Configuration saved to GitHub")
                await interaction.followup.send(embed=embed, ephemeral=True)
                
                # Send a test message to the channel
                test_embed = discord.Embed(
                    title="🦉 Panzuro Anti-Cheat",
                    description=f"✅ **{channel_name} configured successfully!**\n\nThis channel will receive notifications from Panzuro Anti-Cheat.",
                    color=discord.Color.blue()
                )
                test_embed.set_footer(text=f"Configured by {interaction.user}")
                await channel.send(embed=test_embed)
            else:
                await interaction.followup.send("❌ Failed to save configuration to GitHub!", ephemeral=True)
            
            break
    
    if not league_found:
        await interaction.followup.send(f"❌ This server (ID: {guild_id}) is not registered as a league!\n\nPlease contact the Panzuro administrator to register your league.", ephemeral=True)


# ==========================================
# [ SLASH COMMAND: /status ]
# ==========================================
@bot.tree.command(name="status", description="Check your league's current configuration and subscription")
async def status(interaction: discord.Interaction):
    # Check if user has admin permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need Administrator permissions to use this command!", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    guild_id = str(interaction.guild.id)
    
    # Load current licenses.json
    licenses_data = await load_licenses_json()
    if not licenses_data:
        await interaction.followup.send("❌ Failed to load configuration from GitHub!", ephemeral=True)
        return
    
    # Find the league for this guild
    for league in licenses_data.get("leagues", []):
        if league.get("discord_guild_id") == guild_id:
            league_name = league.get("league_name", "Unknown")
            league_id = league.get("league_id", "Unknown")
            status = league.get("subscription", {}).get("status", "Unknown")
            expires_at_str = league.get("subscription", {}).get("expires_at", "Unknown")
            issued_at_str = league.get("subscription", {}).get("issued_at", "Unknown")
            license_key = league.get("subscription", {}).get("license_key", "Unknown")
            required_role_id = league.get("required_role_id", "Not set")
            login_channel_id = league.get("login_channel_id", "Not set")
            alert_channel_id = league.get("alert_channel_id", "Not set")
            
            # Calculate days remaining
            days_remaining = "N/A"
            subscription_emoji = "❓"
            color = discord.Color.blue()
            
            try:
                expires_at = datetime.fromisoformat(expires_at_str.replace('Z', '+00:00'))
                now = datetime.now(expires_at.tzinfo)
                delta = expires_at - now
                days_remaining = delta.days
                
                if status == "active":
                    subscription_emoji = "✅"
                    color = discord.Color.green()
                elif status == "trial":
                    subscription_emoji = "🔸"
                    color = discord.Color.orange()
                elif status == "expired":
                    subscription_emoji = "❌"
                    color = discord.Color.red()
                else:
                    subscription_emoji = "⚠️"
                    color = discord.Color.yellow()
                
                if days_remaining < 0:
                    days_remaining_text = f"⚠️ **EXPIRED** ({abs(days_remaining)} days ago)"
                    color = discord.Color.red()
                elif days_remaining < 7:
                    days_remaining_text = f"⚠️ **{days_remaining} days left** (Expiring soon!)"
                    color = discord.Color.orange()
                elif days_remaining < 30:
                    days_remaining_text = f"⏳ **{days_remaining} days left**"
                else:
                    days_remaining_text = f"✅ **{days_remaining} days left**"
            except:
                days_remaining_text = expires_at_str
            
            # Try to get channels
            login_channel_mention = f"<#{login_channel_id}>" if login_channel_id != "Not set" else "❌ Not configured"
            alert_channel_mention = f"<#{alert_channel_id}>" if alert_channel_id != "Not set" else "❌ Not configured"
            
            # Try to get role
            role_mention = f"<@&{required_role_id}>" if required_role_id != "Not set" else "❌ Not configured"
            
            embed = discord.Embed(
                title=f"🦉 {league_name}",
                description="**League Configuration & Subscription Status**",
                color=color
            )
            embed.add_field(name="League ID", value=f"`{league_id}`", inline=False)
            
            # Subscription info
            embed.add_field(
                name=f"{subscription_emoji} Subscription Status", 
                value=f"**{status.upper()}**", 
                inline=True
            )
            embed.add_field(
                name="📅 Time Remaining", 
                value=days_remaining_text, 
                inline=True
            )
            embed.add_field(
                name="🔑 License Key", 
                value=f"`{license_key}`", 
                inline=False
            )
            embed.add_field(
                name="📆 Issued At", 
                value=issued_at_str.replace('T', ' ').replace('Z', ' UTC'), 
                inline=True
            )
            embed.add_field(
                name="⏰ Expires At", 
                value=expires_at_str.replace('T', ' ').replace('Z', ' UTC'), 
                inline=True
            )
            
            # Channel configuration
            embed.add_field(name="\u200b", value="**Channel Configuration:**", inline=False)
            embed.add_field(name="Required Role", value=role_mention, inline=False)
            embed.add_field(name="Login Channel", value=login_channel_mention, inline=True)
            embed.add_field(name="Alert Channel", value=alert_channel_mention, inline=True)
            
            embed.set_footer(text="Use /setup to configure channels")
            embed.timestamp = datetime.utcnow()
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
    
    await interaction.followup.send(f"❌ This server (ID: {guild_id}) is not registered as a league!", ephemeral=True)


# ==========================================
# [ FUNCTION TO SEND NOTIFICATIONS ]
# ==========================================
async def send_notification(guild_id: str, channel_type: str, embed: discord.Embed):
    """
    Send a notification to the configured channel
    channel_type: "login" or "alert"
    """
    # Load current licenses.json
    licenses_data = await load_licenses_json()
    if not licenses_data:
        print(f"❌ Failed to load licenses.json")
        return False
    
    # Find the league
    for league in licenses_data.get("leagues", []):
        if league.get("discord_guild_id") == guild_id:
            channel_id_key = f"{channel_type}_channel_id"
            channel_id = league.get(channel_id_key)
            
            if not channel_id or channel_id == "Not set":
                print(f"❌ No {channel_type} channel configured for guild {guild_id}")
                return False
            
            # Get the channel
            channel = bot.get_channel(int(channel_id))
            if not channel:
                print(f"❌ Channel {channel_id} not found")
                return False
            
            # Send the message
            try:
                await channel.send(embed=embed)
                print(f"✅ Sent {channel_type} notification to {channel.name}")
                return True
            except Exception as e:
                print(f"❌ Failed to send message: {e}")
                return False
    
    print(f"❌ Guild {guild_id} not found in leagues")
    return False


# ==========================================
# [ HTTP SERVER FOR ANTICHEAT TO CALL ]
# ==========================================
from aiohttp import web

async def handle_webhook(request):
    """
    Endpoint for the anticheat to send notifications
    POST /webhook
    Body: {
        "guild_id": "123456789",
        "type": "login" or "alert",
        "event_type": "LOGIN_SUCCESS",
        "details": "...",
        "username": "...",
        "discord_id": "...",
        "hwid": "..."
    }
    """
    try:
        data = await request.json()
        
        guild_id = data.get("guild_id")
        notification_type = data.get("type")  # "login" or "alert"
        event_type = data.get("event_type")
        details = data.get("details", "")
        username = data.get("username", "Unknown")
        discord_id = data.get("discord_id", "Unknown")
        hwid = data.get("hwid", "Unknown")
        
        # Create embed
        if notification_type == "login":
            color = discord.Color.green()
            title = "✅ User Login"
        else:  # alert
            color = discord.Color.red()
            title = "⚠️ Security Alert"
        
        embed = discord.Embed(
            title=f"🦉 Panzuro Anti-Cheat",
            description=f"**{title}**",
            color=color,
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="Event", value=event_type, inline=False)
        embed.add_field(name="Details", value=details, inline=False)
        embed.add_field(name="Roblox Username", value=username, inline=True)
        embed.add_field(name="Discord", value=f"<@{discord_id}>", inline=True)
        embed.add_field(name="HWID", value=f"`{hwid[:16]}...`", inline=False)
        
        # Send notification
        success = await send_notification(guild_id, notification_type, embed)
        
        if success:
            return web.json_response({"status": "success"})
        else:
            return web.json_response({"status": "error", "message": "Failed to send notification"}, status=500)
    
    except Exception as e:
        print(f"❌ Webhook error: {e}")
        return web.json_response({"status": "error", "message": str(e)}, status=500)


# ==========================================
# [ ROLE CHECK ENDPOINT ]
# ==========================================
async def handle_role_check(request):
    """
    Endpoint for the anticheat to check if user has required role
    POST /check_role
    Body: {
        "guild_id": "123456789",
        "discord_id": "987654321",
        "required_role_id": "555555555"
    }
    Response: {
        "has_role": true/false,
        "error": "error message if any"
    }
    """
    try:
        data = await request.json()
        
        guild_id = data.get("guild_id")
        discord_id = data.get("discord_id")
        required_role_id = data.get("required_role_id")
        
        print(f"🔍 Role check request: Guild={guild_id}, User={discord_id}, Role={required_role_id}")
        
        # Validate input
        if not guild_id or not discord_id:
            return web.json_response({
                "has_role": False,
                "error": "Missing guild_id or discord_id"
            }, status=400)
        
        # If no role is required, allow access
        if not required_role_id or required_role_id == "Not set":
            print(f"✅ No role required for this league")
            return web.json_response({
                "has_role": True,
                "error": None
            })
        
        # Get the guild
        guild = bot.get_guild(int(guild_id))
        if not guild:
            print(f"❌ Guild {guild_id} not found")
            return web.json_response({
                "has_role": False,
                "error": "Guild not found. Make sure the bot is in your Discord server!"
            }, status=404)
        
        # Get the member
        try:
            member = await guild.fetch_member(int(discord_id))
        except discord.NotFound:
            print(f"❌ Member {discord_id} not found in guild {guild_id}")
            return web.json_response({
                "has_role": False,
                "error": "You are not a member of this Discord server!"
            }, status=404)
        except discord.HTTPException as e:
            print(f"❌ Error fetching member: {e}")
            return web.json_response({
                "has_role": False,
                "error": f"Discord API error: {str(e)}"
            }, status=500)
        
        # Check if member has the required role
        has_role = any(role.id == int(required_role_id) for role in member.roles)
        
        if has_role:
            print(f"✅ User {discord_id} has required role {required_role_id}")
            return web.json_response({
                "has_role": True,
                "error": None
            })
        else:
            print(f"❌ User {discord_id} does NOT have required role {required_role_id}")
            # Get role name for better error message
            role = guild.get_role(int(required_role_id))
            role_name = role.name if role else "Unknown Role"
            
            return web.json_response({
                "has_role": False,
                "error": f"You don't have the required role: {role_name}"
            })
    
    except Exception as e:
        print(f"❌ Role check error: {e}")
        return web.json_response({
            "has_role": False,
            "error": f"Internal error: {str(e)}"
        }, status=500)


async def start_http_server():
    """Start HTTP server for receiving webhook calls from anticheat"""
    app = web.Application()
    app.router.add_post('/webhook', handle_webhook)
    app.router.add_post('/check_role', handle_role_check)
    
    # Render.com için port ayarı
    port = int(os.getenv('PORT', 8080))
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    print(f'✅ HTTP server started on port {port}')
    print('✅ Endpoints: /webhook, /check_role')


# ==========================================
# [ RUN BOT ]
# ==========================================
async def main():
    # Config kontrolü
    if not BOT_TOKEN:
        print("❌ FATAL: BOT_TOKEN bulunamadı!")
        return
    
    async with bot:
        # Start HTTP server in background
        bot.loop.create_task(start_http_server())
        
        # Start bot
        await bot.start(BOT_TOKEN)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())