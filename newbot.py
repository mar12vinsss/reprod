import discord
from discord import app_commands
from discord.ext import commands
import os
from dotenv import load_dotenv

# --- ส่วนของการโหลด Token (ความปลอดภัย) ---
load_dotenv()
TOKEN = os.getenv("MY_TOKEN")

class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # ลงทะเบียน Slash Command
        await self.tree.sync()
        print(f"✅ บอท {self.user} ออนไลน์และพร้อมใช้งาน!")

bot = MyBot()

# --- หน้าต่างกรอกข้อความ (Modal) ---
class AnnouncementModal(discord.ui.Modal):
    def __init__(self, channel, mention_val, title_val="", content_val=""):
        super().__init__(title='📝 จะประกาศเรื่องอะไร')
        self.channel = channel
        self.mention_val = mention_val

        self.subject = discord.ui.TextInput(
            label='หัวข้อประกาศ',
            default=title_val,
            placeholder='พิมพ์หัวข้อ...',
            required=True
        )
        self.add_item(self.subject)

        self.content = discord.ui.TextInput(
            label='เนื้อหาประกาศ',
            default=content_val,
            placeholder='พิมพ์เนื้อหาตรงนี้...',
            style=discord.TextStyle.paragraph,
            required=True
        )
        self.add_item(self.content)

    async def on_submit(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title=f"📢 {self.subject.value}",
            description=self.content.value,
            color=discord.Color.blue()
        )
        embed.set_footer(text=f"ตัวอย่างโดย {interaction.user.display_name}")

        view = ConfirmView(self.channel, self.mention_val, self.subject.value, self.content.value)
        await interaction.response.send_message(
            content=f"**👁‍🗨 ตรวจสอบก่อนส่ง (ห้อง: {self.channel.mention} | แท็ก: {self.mention_val if self.mention_val else 'ไม่ได้เลือก'}):**",
            embed=embed,
            view=view,
            ephemeral=True
        )

# --- ปุ่มกด ยืนยัน/แก้ไข (View) ---
class ConfirmView(discord.ui.View):
    def __init__(self, channel, mention_val, title_val, content_val):
        super().__init__(timeout=None)
        self.channel = channel
        self.mention_val = mention_val
        self.title_val = title_val
        self.content_val = content_val

    @discord.ui.button(label="ส่งประกาศเลย", style=discord.ButtonStyle.success, emoji="✅")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        # ส่งประกาศไปยังห้องที่เลือก
        embed = discord.Embed(
            title=f"📢 {self.title_val}",
            description=self.content_val,
            color=discord.Color.blue()
        )
        if interaction.guild.icon:
            embed.set_author(name=interaction.guild.name, icon_url=interaction.guild.icon.url)
        embed.set_footer(text=f"ประกาศโดย {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)

        await self.channel.send(content=self.mention_val, embed=embed)
        await interaction.response.edit_message(content="✅ **ส่งประกาศเรียบร้อยแล้ว**", embed=None, view=None)

    @discord.ui.button(label="แก้ไขเนื้อหา", style=discord.ButtonStyle.secondary, emoji="✏️")
    async def edit(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(
            AnnouncementModal(self.channel, self.mention_val, self.title_val, self.content_val))

# --- คำสั่งหลัก /announce ---
@bot.tree.command(name="announce", description="เริ่มสร้างประกาศ")
async def announce(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("❌ คุณไม่มีสิทธิ์จัดการข้อความ", ephemeral=True)
        return

    view = discord.ui.View()
    select_data = {"mention": ""}

    # ปุ่มเลือกแท็ก
    btn_ev = discord.ui.Button(label="@everyone", style=discord.ButtonStyle.danger)
    async def ev_callback(i):
        select_data["mention"] = "@everyone"
        await i.response.edit_message(content="✅ แท็ก: **@everyone**\nต่อไปเลือก **ห้อง** ด้านล่าง", view=view)
    btn_ev.callback = ev_callback

    btn_hr = discord.ui.Button(label="@here", style=discord.ButtonStyle.primary)
    async def hr_callback(i):
        select_data["mention"] = "@here"
        await i.response.edit_message(content="✅ แท็ก: **@here**\nต่อไปเลือก **ห้อง** ด้านล่าง", view=view)
    btn_hr.callback = hr_callback

    role_select = discord.ui.RoleSelect(placeholder="หรือเลือกยศอื่น...", min_values=1, max_values=1)
    async def role_callback(i):
        select_data["mention"] = role_select.values[0].mention
        await i.response.edit_message(content=f"✅ แท็ก: {select_data['mention']}\nต่อไปเลือก **ห้อง** ด้านล่าง", view=view)
    role_select.callback = role_callback

    channel_select = discord.ui.ChannelSelect(placeholder="เลือกห้องที่จะส่ง", channel_types=[discord.ChannelType.text])
    async def channel_callback(i):
        await i.response.send_modal(AnnouncementModal(channel_select.values[0], select_data["mention"]))
    channel_select.callback = channel_callback

    view.add_item(btn_ev)
    view.add_item(btn_hr)
    view.add_item(role_select)
    view.add_item(channel_select)

    await interaction.response.send_message("⚙️ **ตั้งค่าการประกาศ:**\nเลือกแท็กที่ต้องการก่อน แล้วเลือกห้องตามลำดับครับ", view=view, ephemeral=True)

# --- รันบอท ---
if TOKEN:
    bot.run(TOKEN)
else:
    print("❌ ไม่พบ Token ในไฟล์ .env กรุณาตรวจสอบชื่อตัวแปร!")