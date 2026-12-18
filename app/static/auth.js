import {initializeApp} from './vendor/firebase-app.js'
import {initializeAuth, browserSessionPersistence, createUserWithEmailAndPassword,
  signInWithEmailAndPassword, onAuthStateChanged, signOut, sendPasswordResetEmail} from './vendor/firebase-auth.js'

let auth
export async function connect(changed) {
  const response = await fetch('/api/client-config')
  if (!response.ok) throw new Error('Sign-in is unavailable. You can still analyse locally.')
  const config = await response.json()
  auth = initializeAuth(initializeApp(config), {persistence: browserSessionPersistence})
  onAuthStateChanged(auth, changed)
  await auth.authStateReady()
}
export async function submit(mode, email, password) {
  if (mode === 'reset') return sendPasswordResetEmail(auth, email)
  const method = mode === 'register' ? createUserWithEmailAndPassword : signInWithEmailAndPassword
  return method(auth, email, password)
}
export const logout = () => signOut(auth)
export function message(err) {
  const messages = {
    'invalid-credential':'Check your email and password.',
    'user-not-found':'Check your email and password.',
    'wrong-password':'Check your email and password.',
    'email-already-in-use':'This email is already registered. Try signing in.',
    'invalid-email':'Enter a valid email address.',
    'weak-password':'Choose a stronger password.',
    'too-many-requests':'Too many attempts. Try again later.',
    'network-request-failed':'Connect to the internet and retry.',
    'user-disabled':'This account is disabled.'
  }
  return messages[err.code?.split('/')[1]] || 'We could not complete this request. Check your connection and try again.'
}