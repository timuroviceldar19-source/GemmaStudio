def generate_package(topic: str, content_type: str) -> dict:
    """
    Generates a deterministic content package without calling AI APIs.
    Returns a dictionary of generated fields.
    """
    topic_clean = topic.strip()
    
    if content_type == "ai_tool":
        telegram_text = f"🚀 New AI Tool Alert: {topic_clean}!\n\nThis tool is changing the game for creators. It automates tedious tasks and saves hours of work.\n\nLink in comments!"
        threads_text = f"Just discovered {topic_clean} and it's wild 🤯.\n\nIf you're not using this in your workflow, you're missing out. Who else has tried it?"
        instagram_caption = f"Have you heard of {topic_clean}?\n\nIt's a brand new AI tool that can significantly speed up your content creation process. We've been testing it out and the results are incredible.\n\nCheck our bio for a full breakdown.\n\n#aitools #contentcreation #tech"
        hashtags = ["#aitools", "#ai", "#tech", "#innovation", "#contentcreator"]
        alt_text = f"A screenshot demonstrating the interface of the AI tool {topic_clean}."
        hook_variants = [
            f"Stop doing things manually. {topic_clean} just changed everything.",
            f"I tested {topic_clean} so you don't have to. Here is my review.",
            f"The best AI tool you've never heard of: {topic_clean}."
        ]
    elif content_type == "tutorial":
        telegram_text = f"📚 New Tutorial: Master {topic_clean} step-by-step.\n\nWe broke down the entire process into 5 easy steps so you can start applying it today.\n\nCheck the full guide below."
        threads_text = f"Struggling with {topic_clean}? I just published a new step-by-step guide to help you master it 🧵👇\n\nDrop your questions below!"
        instagram_caption = f"Learn how to master {topic_clean} in just a few steps! 🎓\n\nWe know it can be overwhelming, so we created a beginner-friendly tutorial. Swipe through the carousel to see the breakdown, and save this post for later.\n\nLink in bio for the full written guide.\n\n#tutorial #learning #education"
        hashtags = ["#tutorial", "#howto", "#learning", "#guide", "#tips"]
        alt_text = f"An infographic breaking down the steps to learn {topic_clean}."
        hook_variants = [
            f"The ultimate beginner's guide to {topic_clean}.",
            f"How to learn {topic_clean} in under 10 minutes.",
            f"3 simple steps to master {topic_clean} today."
        ]
    elif content_type == "news":
        telegram_text = f"📰 Breaking News: {topic_clean}\n\nMajor developments happening right now. Here is what you need to know and how it impacts the industry."
        threads_text = f"Breaking: {topic_clean} 🚨\n\nThis is a massive shift. What are your thoughts on this development? Let's discuss."
        instagram_caption = f"🚨 BREAKING: {topic_clean}\n\nBig news in the tech space today! Swipe to read our quick summary of what happened and why it matters for you.\n\nLet us know your thoughts in the comments below!\n\n#technews #breakingnews #update"
        hashtags = ["#news", "#update", "#technews", "#breaking", "#industry"]
        alt_text = f"A news graphic highlighting the headline: {topic_clean}."
        hook_variants = [
            f"Just announced: {topic_clean} explained.",
            f"Why everyone is talking about {topic_clean} today.",
            f"The truth behind the {topic_clean} news."
        ]
    else:
        # Fallback for any unknown content type
        telegram_text = f"Check out this update about {topic_clean}!"
        threads_text = f"Thoughts on {topic_clean}?"
        instagram_caption = f"Deep dive into {topic_clean}. Link in bio."
        hashtags = ["#general", "#update"]
        alt_text = f"An image related to {topic_clean}."
        hook_variants = [
            f"Let's talk about {topic_clean}.",
            f"What you need to know about {topic_clean}.",
            f"My thoughts on {topic_clean}."
        ]

    return {
        "telegram_text": telegram_text,
        "threads_text": threads_text,
        "instagram_caption": instagram_caption,
        "hashtags": hashtags,
        "alt_text": alt_text,
        "hook_variants": hook_variants
    }
