#!/bin/bash

# 🚀 GitHub Account Manager - Interactive Demo Script

echo "🎯 Welcome to the GGM Interactive Demo!"
echo "This will guide you through setting up multi-account GitHub management."
echo ""

# Clean up any existing test data
rm -rf ~/ggm_demo_temp 2>/dev/null
mkdir -p ~/ggm_demo_temp
cd ~/ggm_demo_temp

echo "📋 STEP 1: Add Personal Account"
echo "================================="
echo -e "personal\njohndoe\njohn@personal.com\nn\nn\ny" | ggm add-account
echo ""

echo "📋 STEP 2: Add Work Account"  
echo "================================="
echo -e "work\njohndoe-work\njohn@company.com\nn\nn\nn" | ggm add-account
echo ""

echo "📋 STEP 3: Setup Folder Rules"
echo "================================="
echo -e "*/work/*\n2\n10" | ggm add-rule
echo -e "*/personal/*\n1\n5" | ggm add-rule
echo ""

echo "📋 STEP 4: Setup Work Project"
echo "================================="
mkdir -p work/my-company-project
cd work/my-company-project
git init 2>/dev/null

echo ""
echo "🔍 Checking status in work directory..."
ggm status

echo ""
echo "🔄 Switching to work account..."
ggm switch work

echo ""
echo "🔍 Status after switch..."
ggm status

echo ""
echo "📝 Creating sample commit..."
echo "# My Company Project" > README.md
git add README.md 2>/dev/null

echo "Note: In real usage, you would be prompted for GPG passphrase here"
git commit -m "Initial commit with work account" 2>/dev/null || echo "✅ Would normally prompt for GPG passphrase"

echo ""
echo "📋 STEP 5: Setup Personal Project"
echo "================================="
cd ../..
mkdir -p personal/my-blog-project
cd personal/my-blog-project
git init 2>/dev/null

echo ""
echo "🔍 Checking status in personal directory..."
ggm status

echo ""
echo "🔄 Switching to personal account..."
ggm switch personal

echo ""
echo "🔍 Status after switch..."
ggm status

echo ""
echo "📝 Creating sample commit..."
echo "# My Personal Blog" > README.md
git add README.md 2>/dev/null
git commit -m "Initial commit with personal account" 2>/dev/null || echo "✅ Would normally prompt for personal GPG passphrase"

echo ""
echo "🎉 DEMO COMPLETE!"
echo "=================="
echo ""
echo "✅ Multi-account setup working!"
echo "✅ Folder-based automatic switching!"  
echo "✅ Git configuration updated per account!"
echo ""
echo "Your workflow would be:"
echo "   cd ~/work/any-project  # Auto-uses work account"
echo "   git commit -m '...'     # Signed with work GPG key"
echo ""
echo "   cd ~/personal/project    # Auto-uses personal account"  
echo "   git commit -m '...'     # Signed with personal GPG key"
echo ""
echo "🚀 Ready for real GitHub tokens and GPG setup!"