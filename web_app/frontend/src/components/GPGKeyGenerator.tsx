import React from 'react';
import { Key } from 'lucide-react';

interface GPGKeyGeneratorProps {
  onKeyGenerated: (keyId: string) => void;
}

const GPGKeyGenerator: React.FC<GPGKeyGeneratorProps> = ({ onKeyGenerated }) => {
  const [currentStep, setCurrentStep] = React.useState(0);
  const [isGenerating, setIsGenerating] = React.useState(false);
  const [generationProgress, setGenerationProgress] = React.useState(0);
  const [keyConfig, setKeyConfig] = React.useState({
    account_name: '',
    key_type: 'rsa',
    key_length: 4096,
    name: '',
    email: '',
    comment: '',
    passphrase: '',
    expire_date: ''
  });

  const steps = [
    { title: 'Account Selection', description: 'Choose account for the key' },
    { title: 'Key Type', description: 'Select key algorithm and parameters' },
    { title: 'User Information', description: 'Enter your details' },
    { title: 'Security', description: 'Set passphrase and expiration' },
    { title: 'Generation', description: 'Generate your GPG key' },
    { title: 'Verification', description: 'Test and verify the key' }
  ];

  const handleGenerate = async () => {
    setIsGenerating(true);
    setGenerationProgress(0);
    
    try {
      // Simulate progress updates
      const progressInterval = setInterval(() => {
        setGenerationProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 500);

      const response = await fetch('/api/gpg/keys/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(keyConfig)
      });

      clearInterval(progressInterval);
      setGenerationProgress(100);

      if (response.ok) {
        const result = await response.json();
        onKeyGenerated(result.key_id);
        setCurrentStep(5); // Move to verification step
      } else {
        throw new Error('Key generation failed');
      }
    } catch (error) {
      console.error('Key generation error:', error);
    } finally {
      setIsGenerating(false);
    }
  };

  const renderStepContent = () => {
    switch (currentStep) {
      case 0: // Account Selection
        return (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Select Account
              </label>
              <select
                value={keyConfig.account_name}
                onChange={(e) => setKeyConfig({...keyConfig, account_name: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">Choose an account...</option>
                <option value="personal">Personal</option>
                <option value="work">Work</option>
              </select>
            </div>
          </div>
        );

      case 1: // Key Type
        return (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Key Type
              </label>
              <select
                value={keyConfig.key_type}
                onChange={(e) => setKeyConfig({...keyConfig, key_type: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="rsa">RSA (Recommended)</option>
                <option value="ed25519">Ed25519 (Modern)</option>
                <option value="dsa">DSA (Legacy)</option>
              </select>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Key Length
              </label>
              <select
                value={keyConfig.key_length}
                onChange={(e) => setKeyConfig({...keyConfig, key_length: parseInt(e.target.value)})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value={2048}>2048 bits (Good)</option>
                <option value={4096}>4096 bits (Better)</option>
                <option value={8192}>8192 bits (Best)</option>
              </select>
            </div>
          </div>
        );

      case 2: // User Information
        return (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Full Name
              </label>
              <input
                type="text"
                value={keyConfig.name}
                onChange={(e) => setKeyConfig({...keyConfig, name: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="John Doe"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Email
              </label>
              <input
                type="email"
                value={keyConfig.email}
                onChange={(e) => setKeyConfig({...keyConfig, email: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="john@example.com"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Comment (Optional)
              </label>
              <input
                type="text"
                value={keyConfig.comment}
                onChange={(e) => setKeyConfig({...keyConfig, comment: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Work key"
              />
            </div>
          </div>
        );

      case 3: // Security
        return (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Passphrase
              </label>
              <input
                type="password"
                value={keyConfig.passphrase}
                onChange={(e) => setKeyConfig({...keyConfig, passphrase: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Enter secure passphrase"
              />
              <p className="text-sm text-gray-500 mt-1">
                Leave empty for no passphrase (not recommended)
              </p>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Expiration Date (Optional)
              </label>
              <input
                type="date"
                value={keyConfig.expire_date}
                onChange={(e) => setKeyConfig({...keyConfig, expire_date: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="text-sm text-gray-500 mt-1">
                Leave empty for no expiration
              </p>
            </div>
          </div>
        );

      case 4: // Generation
        return (
          <div className="space-y-6">
            <div className="text-center">
              <Key className="w-16 h-16 mx-auto text-blue-500 mb-4" />
              <h3 className="text-lg font-semibold mb-2">Generating GPG Key</h3>
              <p className="text-gray-600 mb-4">
                Creating your {keyConfig.key_type.toUpperCase()} key with {keyConfig.key_length} bits
              </p>
            </div>
            
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span>Progress</span>
                <span>{generationProgress}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${generationProgress}%` }}
                />
              </div>
            </div>
            
            {generationProgress < 100 && (
              <div className="text-center text-sm text-gray-500">
                <p>Collecting entropy and generating key...</p>
                <p>This may take a few moments.</p>
              </div>
            )}
          </div>
        );

      case 5: // Verification
        return (
          <div className="space-y-4">
            <div className="text-center">
              <div className="w-16 h-16 mx-auto bg-green-100 rounded-full flex items-center justify-center mb-4">
                <Key className="w-8 h-8 text-green-500" />
              </div>
              <h3 className="text-lg font-semibold mb-2">Key Generated Successfully!</h3>
              <p className="text-gray-600">
                Your GPG key has been created and added to your account.
              </p>
            </div>
            
            <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
              <h4 className="font-medium text-blue-900 mb-2">Next Steps:</h4>
              <ul className="text-sm text-blue-800 space-y-1">
                <li>• Test the key with encryption/decryption</li>
                <li>• Upload the public key to keyserver</li>
                <li>• Configure Git to use this key for signing</li>
                <li>• Share your public key with collaborators</li>
              </ul>
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  const canProceed = () => {
    switch (currentStep) {
      case 0: return keyConfig.account_name !== '';
      case 1: return keyConfig.key_type !== '' && keyConfig.key_length > 0;
      case 2: return keyConfig.name !== '' && keyConfig.email !== '';
      case 3: return true; // Passphrase and expiration are optional
      case 4: return false; // Generation step
      case 5: return false; // Verification step
      default: return false;
    }
  };

  return (
    <div className="max-w-2xl mx-auto p-6 bg-white rounded-lg shadow-lg">
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">GPG Key Generator</h2>
        <p className="text-gray-600">Create a new GPG key for secure communication and code signing</p>
      </div>

      {/* Step Indicator */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          {steps.map((step, index) => (
            <div key={index} className="flex items-center">
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
                  index <= currentStep
                    ? 'bg-blue-500 text-white'
                    : 'bg-gray-200 text-gray-500'
                }`}
              >
                {index + 1}
              </div>
              {index < steps.length - 1 && (
                <div
                  className={`w-12 h-0.5 mx-2 ${
                    index < currentStep ? 'bg-blue-500' : 'bg-gray-200'
                  }`}
                />
              )}
            </div>
          ))}
        </div>
        <div className="mt-4">
          <h3 className="text-lg font-medium text-gray-900">{steps[currentStep].title}</h3>
          <p className="text-sm text-gray-600">{steps[currentStep].description}</p>
        </div>
      </div>

      {/* Step Content */}
      <div className="mb-8">
        {renderStepContent()}
      </div>

      {/* Navigation */}
      <div className="flex justify-between">
        <button
          onClick={() => setCurrentStep(Math.max(0, currentStep - 1))}
          disabled={currentStep === 0}
          className="px-4 py-2 text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Previous
        </button>

        {currentStep === 4 ? (
          <button
            onClick={handleGenerate}
            disabled={isGenerating || !canProceed()}
            className="px-4 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isGenerating ? 'Generating...' : 'Generate Key'}
          </button>
        ) : currentStep < 4 ? (
          <button
            onClick={() => setCurrentStep(currentStep + 1)}
            disabled={!canProceed()}
            className="px-4 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next
          </button>
        ) : (
          <button
            onClick={() => onKeyGenerated('')}
            className="px-4 py-2 bg-green-500 text-white rounded-md hover:bg-green-600"
          >
            Finish
          </button>
        )}
      </div>
    </div>
  );
};

export default GPGKeyGenerator;