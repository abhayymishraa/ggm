#!/bin/bash

# GitHub Account Manager - Professional Build System

set -e

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0;0m'

# Logging functions
log_info() {
    echo -e "${GREEN}[BUILD-INFO]${NC} $1${NC}"
}

log_error() {
    echo -e "${RED}[BUILD-ERROR]${NC} $1${NC}"
}

log_success() {
    echo -e "${GREEN}[BUILD-SUCCESS]${NC} $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}[BUILD-WARN]${NC} $1${NC}"
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to get system information
get_system_info() {
    echo "System Information:"
    echo "  OS: $(uname -s)"
    echo " Shell: $0"
    echo "  Python: $(python3 --version 2>/dev/null || echo "Not available")"
    echo "  GGM: $(python3 -c "import ggm; print(ggm.__version__)" 2>/dev/null || echo "Not available")"
}

# Function to install Python dependencies
install_python_deps() {
    log_info "Installing Python dependencies..."
    
    # Check for pip
    if command_exists pip; then
        log_info "Upgrading pip..."
        python3 -m pip install --upgrade pip setuptools wheel
    else
        log_error "pip not found. Please install Python and pip first"
        return 1
    fi
    
    # Install basic dependencies
    log_info "Installing basic dependencies..."
    python3 -m pip install "rich>=13.0.0" "textual>=0.41.0" "pydantic>=2.0.0" "click>=8.0.0" "PyGithub>=1.59.0" "cryptography>=41.0.0" "keyring>=24.0.0"
    log_success "Basic dependencies installed"
}

# Function to install build tools
install_build_tools() {
    log_info "Installing build tools..."
    
    python3 -m pip install "hatchling" "black" "ruff" "mypy" "twine"
    log_success "Build tools installed"
}

# Function to install test tools
install_test_tools() {
    log_info "Installing test tools..."
    
    python3 -m pip install "pytest>=7.0.0" "pytest-cov>=4.0.0" "pytest-xdist>=3.0.0"
    log_success "Test tools installed"
}

# Function to install all development dependencies
install_dev_deps() {
    log_info "Installing development dependencies..."
    
    # Install development-specific packages
    python3 -m pip install -e ".[dev]"
    log_success "Development dependencies installed"
}

# Function to lint Python files
lint_python() {
    log_info "Linting Python files..."
    
    if command_exists ruff; then
        log_info "Running ruff linter..."
        ruff check . --output-format=github --output-file=ruff-report.json
        if [ $? -eq 0 ]; then
            log_success "Ruff linting passed"
        else
            log_error "Ruff linting failed"
        fi
    
    if command_exists black; then
        log_info "Running Black formatter check..."
        black --check .
        if [ $? -eq 0 ]; then
            log_success "Black formatting passed"
        else
            log_error "Black formatting failed"
        fi
    
    if command_exists mypy; then
        log_info "Running MyPy type checking..."
        mypy ggm/ --ignore-missing-imports
        if [ $? -eq 0 ]; then
            log_success "MyPy type checking passed"
        else
            log_warning "MyPy not found. Skipping type checking."
        fi
    
    log_success "Linting completed"
}

# Function to run type checking
type_check() {
    log_info "Running type checks..."
    
    if command_exists mypy; then
        mypy ggm/ --ignore-missing-imports
        if [ $? -eq 0 ]; then
            log_success "Type checking passed"
        else
            log_warning "MyPy not found. Skipping type checking."
        fi
    
    log_success "Type checking completed"
}

# Function to run tests
run_tests() {
    log_info "Running test suite..."
    
    if command_exists pytest; then
        log_info "Running pytest with coverage..."
        pytest tests/ -v --tb=short --cov=ggm --cov-report=term-missing --cov-report=html --cov-report=xml --tb=short
        if [ $? -eq 0 ]; then
            log_success "Test suite passed"
            log_info "Coverage reports generated"
        else
            log_error "Test suite failed"
            return 1
    fi
    else
        log_error "Pytest not found. Install with: pip install pytest"
        return 1
    fi
}

# Function to build package
build_package() {
    log_info "Building package..."
    
    if command_exists python; then
        python3 -m build
        if [ $? -eq 0 ]; then
            log_success "Package built successfully"
            log_info "Built artifacts:"
            ls -la dist/
        else
            log_error "Build failed. Python not found."
            return 1
    fi
    
    log_success "Build process completed"
    return 0
}

# Function to check package
check_package() {
    log_info "Checking package integrity..."
    
    if command_exists python && [ -d "dist" ]; then
        if command_exists twine; then
            log_info "Checking package with twine..."
            twine check dist/* 2>/dev/null
            if [ $? -eq 0 ]; then
                log_success "Package check passed"
            else
                log_warning("Package check found warnings")
            fi
        else
            log_warning("Twine not available. Skipping package check.")
        fi
    
    log_success "Package check completed"
}

# Function to clean build artifacts
clean_build() {
    log_info "Cleaning build artifacts..."
    rm -rf build/ dist/ *.egg-info/ .pytest_cache/ .coverage htmlcov/ 2>/dev/null
    log_success "Build artifacts cleaned"
}

# Function to prepare release
prepare_release() {
    log_info "Preparing for release..."
    
    # Check git status
    if command_exists git; then
        current_branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "no-git")
        if [ "$current_branch" != "main" ]; then
            log_warning "Not on main branch. Current: $current_branch"
            return 1
        fi
    
    # Check for uncommitted changes
    if command_exists git && [ -n "$(git status --porcelain)" ]; then
            log_error "Uncommitted changes found. Please commit or stash before release."
            return 1
    fi
    
    log_success "Release preparation completed"
    return 0
}

# Function to publish
publish() {
    log_info "Publishing to PyPI..."
    
    if [ -d "dist" ] && command_exists twine; then
        twine upload dist/*
        if [ $? -eq 0 ]; then
            log_success "Package published to PyPI successfully"
            log_info "Published to PyPI successfully"
        else
        log_error "Cannot publish to PyPI. Twine not available or no dist directory."
            return 1
    fi
    
    return 0
}

# Function to clean build artifacts
clean() {
    log_info "Cleaning all artifacts..."
    rm -rf venv build/ dist/ *.egg-info/ .pytest_cache/ .coverage htmlcov/ 2>/dev/null
    log_success "All artifacts cleaned"
}

# Function to install system dependencies (cross-platform)
install_system_deps() {
    # Detect OS and install appropriate dependencies
    case "$(uname -s)" in
        Darwin*)
            install_macos_deps
            ;;
        Linux*)
            install_linux_deps
            ;;
        CYGWIN*|MINGW*|MSYS*)
            install_windows_deps
            ;;
        *)
            log_warning "Unknown OS. Please install git, gnupg, and Python 3 manually."
        ;;
    esac
}

# Function to install macOS dependencies
install_macos_deps() {
    log_info "Installing macOS dependencies..."
    if command_exists brew; then
        brew update && brew install git gnupg pinentry-mac
        log_success "macOS dependencies installed"
    else
        log_warning "Homebrew not found. Please install git and gnupg manually."
}

# Function to install Linux dependencies
install_linux_deps() {
    log_info "Installing Linux dependencies..."
    sudo apt-get update && sudo apt-get install -y git gnupg pinentry-curses curl python3 python3 python3-pip python3-venv
    log_success "Linux dependencies installed"
}

# Function to install Windows dependencies
install_windows_deps() {
    log_info "Installing Windows dependencies..."
    choco install git gpg
    log_success "Windows dependencies installed"
}

# Function to run full CI/CD pipeline
run_ci_cd() {
    log_info "Running full CI/CD pipeline..."
    
    # Install dependencies
    install_python_deps
    
    # Run linting
    run_lint
    if [ $? -neq 0 ]; then
        log_error "Linting failed. Aborting pipeline."
        return 1
    fi
    
    # Run tests
    run_tests
    if [ $? -neq 0 ]; then
        log_error "Tests failed. Aborting pipeline."
        return 1
    fi
    
    # Build package
    build_package
    if [ $? -neq 0 ]; then
        log_error "Build failed. Aborting pipeline."
        return 1
    fi
    
    # Check package
    check_package
    if [ $? -neq 0 ]; then
        log_error "Package check failed. Aborting pipeline."
        return 1
    fi
    
    # Prepare for release
    prepare_release
    if [ $? -neq 0 ]; then
        log_error "Release preparation failed. Aborting pipeline."
        return 1
    fi
    
    # Publish
    if [ "$1" = "publish" ]; then
        publish
            if [ $? -eq 0 ]; then
                log_success "CI/CD pipeline completed successfully"
            else
                log_error "Publish failed. Aborting pipeline."
                return 1
            fi
        else
            log_warning("Cannot prepare for release in current mode.")
            return 1
        fi
    
    log_success "CI/CD pipeline completed successfully"
    return 0
}

# Function to run development build
run_dev_build() {
    log_info "Running development build..."
    
    # Install development dependencies
    setup_dev_env
    
    # Run linting
    run_lint
    
    # Run type checking
    run_type_check
    
    # Run tests
    run_tests
    
    # Build package
    build_package
    
    log_success "Development build completed"
    return 0
}

# Main menu
show_menu() {
    echo "GitHub Account Manager - Professional Build System"
    echo "=========================================="
    echo ""
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  deps       Install system dependencies"
    echo "  install     Install Python dependencies"
    echo "  lint       Run code quality checks"
    echo "  test       Run test suite"
    echo "  build      Build package"
    echo "  check      Check package integrity"
    echo "  clean      Clean build artifacts"
    echo "  dev-build   Run development build"
    echo "  ci-cd      Run full CI/CD pipeline"
    echo "  publish    Publish to PyPI"
    echo "  prepare-release Prepare for release"
    echo "  status     Show build status"
    echo "  system     Show system information"
    echo "  help           Show this help"
    echo ""
    echo "Options:"
    echo "  --env ENV         Set environment (dev|test|prod)"
    echo "  --verbose, -v    Verbose output"
    echo "Environment variables:"
    echo "  GGM_VERBOSE       Enable verbose logging"
    echo "  GGM_ENV          Build environment"
    echo ""
    echo "Examples:"
    echo "  $0 deps       # Install system dependencies"
    echo "  install     Install Python dependencies"
    echo "  test       Run test suite"
    echo "  lint       Run code quality checks"
    echo "  build      Build package"
    echo "  check      Check package integrity"
    echo "  clean      Clean build artifacts"
    echo "  dev-build   Run development build"
    echo "  ci-cd      Run full CI/CD pipeline"
    echo "  publish    Publish to PyPI"
    echo "  prepare-release Prepare for release"
    echo "  status     Show build status"
    echo "  system     Show system information"
    echo "  help           Show this help"
    echo ""
    echo "Options:"
    echo "  --env ENV         Set environment (dev|test|prod)"
    echo "  --verbose, -v    Verbose output"
    echo "Environment variables:"
    echo "  GGM_VERBOSE       Enable verbose logging"
    echo "  GGM_ENV          Build environment"
    echo ""
    echo "Examples:"
    echo "  $0 deps       # Install system dependencies"
    echo "  install     # Install Python dependencies"
    echo "  test       # Run test suite"
    echo "  lint       Run code quality checks"
    echo "  build      Build package"
    echo "  check      Check package integrity"
    echo "  clean      Clean build artifacts"
    echo "  dev-build   Run development build"
    echo "  ci-cd      Run full CI/CD pipeline"
    echo "  publish    Publish to PyPI"
    echo "  prepare-release Prepare for release"
    echo "  status     Show build status"
    echo "  system     Show system information"
    echo "  help           Show this help"
    echo ""
    echo "  clean-all       # Clean all artifacts"
}

# Parse command line arguments
ENV="dev"
VERBOSE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --env)
            ENV="$2"
            shift
            ;;
        --verbose|-v)
            VERBOSE=true
            shift
            ;;
        *)
            break
            ;;
    esac
    shift
done

# Enable verbose mode
if [ "$VERBOSE" = "true" ]; then
    set -x
    log_info "Verbose mode enabled"
fi

# Execute command
case "${1:-help}" in
    lint)
        log_info "Running with environment: $ENV"
        run_lint
        ;;
    test)
        log_info "Running with environment: $ENV"
        run_tests
        ;;
    build)
        log_info "Running with environment: $ENV"
        build_package
        ;;
    check)
        check_package
        ;;
    clean)
        clean_build
        ;;
    dev-build)
        log_info "Running with environment: $ENV"
        setup_dev_env
        ;;
    ci-cd)
        run_ci_cd
        ;;
    publish)
        build_package
            if [ "$ENV" = "dev" ]; then
                prepare_release
                publish
            else
                log_warning("Cannot prepare for release in development mode.")
            fi
        ;;
        prepare-release)
            prepare_release
            if [ $? -eq 0 ]; then
                publish
            else
                log_warning("Cannot prepare for release in current mode.")
            fi
            ;;
        ;;
        status)
            show_build_status
            ;;
        system)
            show_system_info
            ;;
        help)
            show_help
            ;;
        clean-all)
            clean_build
            ;;
        *)
            log_error "Unknown command: $1"
            show_help
            ;;
    esac
done

# Main script execution
if [ "${BASH_SOURCE[0]}" != "${0}" ]; then
    main "$@"
else
    main help
fi