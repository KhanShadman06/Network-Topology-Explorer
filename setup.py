"""
Network Topology Explorer - Quick Setup Script
This script initializes the project and starts all services
"""

import subprocess
import sys
import os
import time

def run_command(cmd, cwd=None, check=True):
    """Run a shell command"""
    print(f"\n🚀 Running: {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd, check=check)
    return result.returncode == 0

def check_prerequisites():
    """Check if required tools are installed"""
    print("📋 Checking prerequisites...")
    
    requirements = {
        "docker": "docker --version",
        "docker-compose": "docker-compose --version",
        "python3": "python3 --version",
        "node": "node --version"
    }
    
    missing = []
    for tool, cmd in requirements.items():
        if not run_command(cmd, check=False):
            missing.append(tool)
    
    if missing:
        print(f"\n❌ Missing requirements: {', '.join(missing)}")
        print("\nPlease install the missing tools and try again.")
        sys.exit(1)
    
    print("✅ All prerequisites met!")

def setup_environment():
    """Setup environment files"""
    print("\n📝 Setting up environment...")
    
    if not os.path.exists(".env"):
        print("Creating .env file from .env.example...")
        run_command("cp .env.example .env")
        print("\n⚠️  Please edit .env file and update the following:")
        print("   - SECRET_KEY (generate a random string)")
        print("   - ENCRYPTION_KEY (run: python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')")
        print("   - Database passwords")
        response = input("\nHave you updated the .env file? (y/n): ")
        if response.lower() != 'y':
            print("Please update .env file and run this script again.")
            sys.exit(0)
    
    print("✅ Environment configured!")

def build_and_start_services():
    """Build and start Docker services"""
    print("\n🐳 Building Docker images...")
    run_command("docker-compose build")
    
    print("\n🚀 Starting services...")
    run_command("docker-compose up -d")
    
    print("\n⏳ Waiting for services to be ready...")
    time.sleep(10)
    
    # Check service health
    print("\n🏥 Checking service health...")
    services = ["postgres", "redis", "backend"]
    for service in services:
        if run_command(f"docker-compose ps {service} | grep 'Up'", check=False):
            print(f"   ✅ {service}")
        else:
            print(f"   ❌ {service} - Check logs with: docker-compose logs {service}")

def run_migrations():
    """Run database migrations"""
    print("\n📊 Running database migrations...")
    run_command("docker-compose exec -T backend alembic upgrade head")
    print("✅ Database initialized!")

def create_admin_user():
    """Create initial admin user"""
    print("\n👤 Creating admin user...")
    print("This will create an admin user for the application.")
    
    # This would typically call a management script
    # For now, just print instructions
    print("\n⚠️  To create an admin user, run:")
    print("   docker-compose exec backend python -m app.scripts.create_admin")

def display_urls():
    """Display application URLs"""
    print("\n" + "="*60)
    print("🎉 Network Topology Explorer is ready!")
    print("="*60)
    print("\n📍 Access the application at:")
    print("   Frontend:        http://localhost:3000")
    print("   API:             http://localhost:8000")
    print("   API Docs:        http://localhost:8000/docs")
    print("   Celery Flower:   http://localhost:5555")
    print("\n📝 View logs:")
    print("   docker-compose logs -f")
    print("\n🛑 Stop services:")
    print("   docker-compose down")
    print("\n" + "="*60)

def main():
    """Main setup function"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║    Network Topology Explorer - Quick Setup                   ║
║    Production-Ready Network Visualization & Management       ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    try:
        check_prerequisites()
        setup_environment()
        build_and_start_services()
        run_migrations()
        create_admin_user()
        display_urls()
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Setup failed: {str(e)}")
        print("\nFor manual setup, see README.md")
        sys.exit(1)

if __name__ == "__main__":
    main()
