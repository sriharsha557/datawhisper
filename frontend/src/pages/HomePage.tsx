import React from 'react';
import { useNavigate } from 'react-router-dom';

const HomePage: React.FC = () => {
  const navigate = useNavigate();

  const handleGetStarted = () => {
    navigate('/workflow');
  };

  return (
    <div className="space-y-8">
      <div className="text-center">
        <div className="mb-6">
          <img
            src="/datawhisper_logo.svg"
            alt="DataWhisper Logo"
            className="h-24 w-auto mx-auto mb-4"
          />
        </div>
        <h2 className="text-3xl font-bold text-gray-900 mb-4">
          Welcome to DataWhisper
        </h2>
        <p className="text-lg text-gray-600 max-w-3xl mx-auto">
          Understand what your data actually is, 
          identify what metrics are meaningful, and define what your dashboard should do 
          before you even design the visuals.
        </p>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        <div className="card text-center">
          <div className="mb-4">
            <img 
              src="/datasources.jpg" 
              alt="Connect Data Sources" 
              className="w-full h-48 object-cover rounded-lg mb-4"
            />
          </div>
          <h3 className="text-xl font-semibold text-gray-900 mb-3">
            1. Understand Your Data
          </h3>
          <p className="text-gray-600">
            Connect to your data sources and discover what your data actually contains. 
            Profile data types, relationships, and quality to build clarity before modeling.
          </p>
        </div>
        
        <div className="card text-center">
          <div className="mb-4">
            <img 
              src="/datamodel.jpg" 
              alt="Generate Models" 
              className="w-full h-48 object-cover rounded-lg mb-4"
            />
          </div>
          <h3 className="text-xl font-semibold text-gray-900 mb-3">
            2. Model for Clarity
          </h3>
          <p className="text-gray-600">
            Create dimensional models that make sense of your data structure. 
            Define facts, dimensions, and relationships that align with business logic.
          </p>
        </div>
        
        <div className="card text-center">
          <div className="mb-4">
            <img 
              src="/kpi.png" 
              alt="Preview KPIs" 
              className="w-full h-48 object-cover rounded-lg mb-4"
            />
          </div>
          <h3 className="text-xl font-semibold text-gray-900 mb-3">
            3. Define Meaningful Metrics
          </h3>
          <p className="text-gray-600">
            Identify which metrics actually matter for your business decisions. 
            Prototype KPIs and validate their meaning before building dashboards.
          </p>
        </div>
      </div>
      
      <div className="text-center">
        <button 
          onClick={handleGetStarted}
          className="btn-primary text-lg px-8 py-3"
        >
          Get Started
        </button>
      </div>
    </div>
  );
};

export default HomePage;