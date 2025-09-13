'use client'

import { signIn, getSession } from 'next-auth/react'
import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Shield, Bot, Zap, Lock } from 'lucide-react'

export default function SignIn() {
  const [isLoading, setIsLoading] = useState(false)
  const router = useRouter()

  useEffect(() => {
    // Check if user is already authenticated
    getSession().then((session) => {
      if (session) {
        router.push('/dashboard')
      }
    })
  }, [router])

  const handleSignIn = async () => {
    setIsLoading(true)
    try {
      await signIn('keycloak', { 
        callbackUrl: '/dashboard',
        redirect: true 
      })
    } catch (error) {
      console.error('Sign in error:', error)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800">
      <div className="max-w-4xl mx-auto px-4 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center">
          {/* Left side - Branding */}
          <div className="text-center lg:text-left space-y-6">
            <div className="flex items-center justify-center lg:justify-start space-x-3">
              <div className="p-3 bg-primary rounded-xl">
                <Bot className="h-8 w-8 text-primary-foreground" />
              </div>
              <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                  Enterprise AI
                </h1>
                <p className="text-lg text-gray-600 dark:text-gray-300">
                  Automation Platform
                </p>
              </div>
            </div>
            
            <div className="space-y-4">
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white">
                Intelligent Automation at Scale
              </h2>
              <p className="text-lg text-gray-600 dark:text-gray-300">
                Streamline your enterprise operations with AI-powered workflows, 
                document processing, and intelligent data management.
              </p>
            </div>

            {/* Features */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-8">
              <div className="flex flex-col items-center space-y-2 p-4">
                <Shield className="h-8 w-8 text-primary" />
                <h3 className="font-medium text-gray-900 dark:text-white">Secure</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400 text-center">
                  Enterprise-grade security with PII detection
                </p>
              </div>
              <div className="flex flex-col items-center space-y-2 p-4">
                <Zap className="h-8 w-8 text-primary" />
                <h3 className="font-medium text-gray-900 dark:text-white">Fast</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400 text-center">
                  Real-time processing with streaming responses
                </p>
              </div>
              <div className="flex flex-col items-center space-y-2 p-4">
                <Lock className="h-8 w-8 text-primary" />
                <h3 className="font-medium text-gray-900 dark:text-white">Compliant</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400 text-center">
                  Full audit trails and data governance
                </p>
              </div>
            </div>
          </div>

          {/* Right side - Login */}
          <div className="flex justify-center lg:justify-end">
            <Card className="w-full max-w-md">
              <CardHeader className="space-y-1">
                <CardTitle className="text-2xl font-bold text-center">
                  Welcome Back
                </CardTitle>
                <CardDescription className="text-center">
                  Sign in to your account to continue
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="text-center">
                  <p className="text-sm text-muted-foreground mb-4">
                    Use your enterprise credentials to access the platform
                  </p>
                  
                  <Button
                    onClick={handleSignIn}
                    disabled={isLoading}
                    className="w-full"
                    size="lg"
                  >
                    {isLoading ? (
                      <div className="flex items-center space-x-2">
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                        <span>Signing in...</span>
                      </div>
                    ) : (
                      <div className="flex items-center space-x-2">
                        <Shield className="h-4 w-4" />
                        <span>Sign in with SSO</span>
                      </div>
                    )}
                  </Button>
                </div>

                <div className="text-center">
                  <p className="text-xs text-muted-foreground">
                    Powered by Keycloak • Enterprise SSO
                  </p>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
