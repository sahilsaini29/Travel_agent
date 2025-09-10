import streamlit as st
import os
from dotenv import load_dotenv
import httpx
from langchain_openai import ChatOpenAI
import io
from datetime import datetime

# Load environment variables
load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")
BASE_URL = os.getenv("OPENAI_BASE_URL")
MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

# Initialize LLM with HTTP client (SSL bypass for custom APIs)
client = httpx.Client(verify=False)
llm = ChatOpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    model=MODEL,
    http_client=client
)

# Country → language map
country_language_map = {
    "japan": "Japanese",
    "france": "French",
    "germany": "German",
    "china": "Chinese",
    "spain": "Spanish",
    "italy": "Italian",
    "south korea": "Korean",
    "russia": "Russian",
    "brazil": "Portuguese",
    "saudi arabia": "Arabic",
    "thailand": "Thai",
    "turkey": "Turkish",
    "mexico": "Spanish",
    "netherlands": "Dutch",
    "vietnam": "Vietnamese",
    "indonesia": "Indonesian",
    "india": "Hindi",
    "pakistan": "Urdu",
    "bangladesh": "Bengali",
    "egypt": "Arabic",
    "iran": "Persian",
    "usa": "English",
    "united states": "English",
    "canada": "English",
    "uk": "English",
    "united kingdom": "English",
    "australia": "English"
    # Extend as needed
}

def get_language(country):
    return country_language_map.get(country.lower().strip(), "English")

# ================= Streamlit UI =================

st.set_page_config(page_title="✈️ Travel Document Checklist Agent", layout="centered")
st.title("🧳 Travel Document Checklist Agent & itinerary recommender")

st.markdown("Get a **personalized travel document checklist** + recommendations for your trip!")

# Step 1: Who is traveling?
traveler_type = st.selectbox("👤 Who is traveling?", [
    "Select...", "Myself", "My family", "My friend", "A colleague", "Someone else"
])

# Conditional input for family or friend
num_adults = None
num_kids = None
num_friends = None

if traveler_type == "My family":
    num_adults = st.number_input("Number of adults:", min_value=1, max_value=20, value=2)
    num_kids = st.number_input("Number of kids:", min_value=0, max_value=20, value=0)
elif traveler_type == "My friend":
    num_friends = st.number_input("Number of friends traveling:", min_value=1, max_value=50, value=1)

# Step 2: Purpose
purpose = st.selectbox("🎯 What is the purpose of travel?", [
    "Select...", "Business", "Tourism", "Higher studies", "Medical reasons", "Work/Employment", "Conference/Event"
])

# Step 3: Destination country
destination_country = st.text_input("🌍 Destination Country", placeholder="e.g., Japan")

# Step 4: Source country
source_country = st.text_input("🏠 Source Country", placeholder="e.g., India")

# Step 5: Travel dates
start_date = st.date_input("📅 Travel Start Date")
end_date = st.date_input("📅 Travel End Date")

# Step 6: Remarks / Description
remarks = st.text_area("📝 Remarks / Trip Description", placeholder="e.g., Visiting with family for 2 weeks, interested in food and culture.")

# Submit
if st.button("Generate Checklist and Recommendations"):
    # Basic validation
    if "Select..." in [traveler_type, purpose] or not destination_country.strip() or not source_country.strip():
        st.warning("⚠️ Please fill in all required fields.")
    elif end_date < start_date:
        st.warning("⚠️ End date cannot be before start date.")
    else:
        with st.spinner("Generating your travel checklist and suggestions..."):

            try:
                # Detect languages
                destination_language = get_language(destination_country)
                source_language = get_language(source_country)

                # Determine languages to include
                languages = {"English"}
                if destination_language.lower() != "english":
                    languages.add(destination_language)
                if source_language.lower() != "english":
                    languages.add(source_language)
                languages_list = ", ".join(languages)

                # Build traveler count details
                traveler_count_info = ""
                if traveler_type == "My family":
                    traveler_count_info = f"{num_adults} adults and {num_kids} kids are traveling as a family."
                elif traveler_type == "My friend":
                    traveler_count_info = f"{num_friends} friends are traveling together."
                else:
                    traveler_count_info = f"Traveler type: {traveler_type}"

                # Calculate trip length in days
                trip_length = (end_date - start_date).days + 1

                # Build LLM prompt
                user_context = (
                    f"{traveler_type} is traveling from {source_country} to {destination_country} "
                    f"for {purpose.lower()}.\n"
                    f"{traveler_count_info}\n"
                    f"Trip dates: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')} ({trip_length} days)."
                )

                full_prompt = f"""
You are a knowledgeable travel assistant.

Based on the details below, do the following:

1. **Generate a personalized travel document checklist** (e.g., passport, visa, insurance).  
Return this checklist in these languages: {languages_list}. Use clear headings like `=== English ===`. and make it in bold letters

2. **Provide a detailed recommendation section**, including:
   - Must-see places in the capital city of {destination_country}
   - Travel advisory and cultural tips
   - Suggested medicines and health precautions
   - Essential travel items (like portable chargers, adapters, etc.)
   - Weather forecast tips considering the trip length ({trip_length} days)
   - Suggestions based on the purpose of travel and trip description

Details:
{user_context}

Additional Trip Info:
{remarks}

Structure your response clearly into sections:
=== Travel Document Checklist ===  
(multilingual)

=== Recommendations & Itinerary ===  
(English only)
"""

                response = llm.invoke(full_prompt)
                checklist_text = response.content.strip()

                st.success("✅ Generated checklist and recommendations:")
                st.markdown(checklist_text, unsafe_allow_html=True)

                # Prepare download buffer as bytes
                buffer = io.BytesIO(checklist_text.encode("utf-8"))

                st.download_button(
                    label="📥 Download Full Report (.txt)",
                    data=buffer,
                    file_name=f"travel_checklist_{traveler_type.lower().replace(' ', '_')}_{destination_country.lower().replace(' ', '_')}.txt",
                    mime="text/plain"
                )

            except Exception as e:
                st.error(f"❌ Error generating response:\n{e}")
