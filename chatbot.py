from transformers import pipeline

# Load model once when app starts
chatbot_pipeline = pipeline("text-generation", model="gpt2")

def get_chatbot_response(prompt):
    # Generate up to 50 tokens as a reply
    responses = chatbot_pipeline(prompt, max_length=50, num_return_sequences=1)
    reply = responses[0]["generated_text"]
    # Remove prompt from start for cleaner reply
    if reply.lower().startswith(prompt.lower()):
        reply = reply[len(prompt):].strip()
    return reply
