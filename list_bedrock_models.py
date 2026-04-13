"""List available Bedrock models."""
import boto3
import json

def list_claude_models():
    """List all Claude models available in Bedrock."""
    print("="*60)
    print("Available Claude Models in Amazon Bedrock")
    print("="*60)
    
    try:
        client = boto3.client('bedrock', region_name='us-east-1')
        
        response = client.list_foundation_models()
        
        claude_models = [
            model for model in response['modelSummaries']
            if 'claude' in model['modelId'].lower()
        ]
        
        if not claude_models:
            print("\n⚠ No Claude models found!")
            print("Make sure you have requested model access in Bedrock console.")
            return
        
        print(f"\nFound {len(claude_models)} Claude models:\n")
        
        for model in claude_models:
            model_id = model['modelId']
            model_name = model.get('modelName', 'N/A')
            provider = model.get('providerName', 'N/A')
            
            # Check if it's Sonnet
            if 'sonnet' in model_id.lower() or 'sonnet' in model_name.lower():
                print(f"✓ {model_name}")
                print(f"  Model ID: {model_id}")
                print(f"  Provider: {provider}")
                print()
        
        print("="*60)
        print("\nTo use a model, copy the 'Model ID' to your .env file:")
        print("BEDROCK_MODEL_ID=<Model ID from above>")
        print("="*60)
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check AWS credentials: aws sts get-caller-identity")
        print("2. Check region: us-east-1")
        print("3. Request model access in Bedrock console")

if __name__ == "__main__":
    list_claude_models()
