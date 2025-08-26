import React, { useState } from 'react';
import axios from 'axios';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { Box, Button, Card, CardContent, CircularProgress, Container, TextField, Typography, GlobalStyles, Paper, Grid } from '@mui/material';

function App() {
  const [form, setForm] = useState({
    ticker: 'TSLA',
    start_date: '2023-05-01',
    end_date: '2023-05-15',
    initial_cash: 100000,
    agent_persona: 'You are an aggressive contrarian trader. Your guiding principle is \'buy fear, sell greed\'. You actively look to BUY when negative news causes a price drop.'
  });
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleInputChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setResults(null);

    // --- THIS IS THE CORRECTED PART ---
    // We build the request data directly from our 'form' state variable.
    const requestData = {
        ticker: form.ticker,
        start_date: form.start_date,
        end_date: form.end_date,
        initial_cash: parseFloat(form.initial_cash),
        agent_persona: form.agent_persona
    };
    // ---------------------------------

    try {
      const response = await axios.post('http://127.0.0.1:8000/backtest/', requestData);
      setResults(response.data);
    } catch (err) {
      const errorMessage = err.response?.data?.detail || err.message || 'An unknown error occurred.';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <GlobalStyles styles={{ body: { backgroundColor: '#f0f2f5' } }} />
      <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
        <Typography variant="h3" component="h1" gutterBottom sx={{ fontWeight: 'bold', color: '#1a237e', textAlign: 'center' }}>
          Autonomous Financial Agent
        </Typography>
        <Grid container spacing={4}>
          <Grid item xs={12} md={4}>
            <Card component={Paper} elevation={3} sx={{ borderRadius: 2, height: '100%' }}>
              <CardContent sx={{ p: 3 }}>
                <Typography variant="h5" component="h2" gutterBottom>Mission Control</Typography>
                <Box component="form" onSubmit={handleSubmit} noValidate sx={{ mt: 2 }}>
                  <TextField name="agent_persona" label="Agent Persona" value={form.agent_persona} onChange={handleInputChange} fullWidth margin="normal" multiline rows={4} />
                  <TextField name="ticker" label="Ticker Symbol" value={form.ticker} onChange={handleInputChange} fullWidth margin="normal" />
                  <TextField name="start_date" label="Start Date" type="date" value={form.start_date} onChange={handleInputChange} fullWidth margin="normal" InputLabelProps={{ shrink: true }} />
                  <TextField name="end_date" label="End Date" type="date" value={form.end_date} onChange={handleInputChange} fullWidth margin="normal" InputLabelProps={{ shrink: true }} />
                  <TextField name="initial_cash" label="Initial Cash" type="number" value={form.initial_cash} onChange={handleInputChange} fullWidth margin="normal" />
                  <Button type="submit" variant="contained" size="large" disabled={loading} fullWidth sx={{ mt: 2, py: 1.5 }}>
                    {loading ? <CircularProgress size={24} color="inherit" /> : 'Deploy Agent'}
                  </Button>
                </Box>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={8}>
            {error && <Typography color="error">{error}</Typography>}
            {!results && !loading && <Typography>Run a simulation to see the results.</Typography>}
            {loading && <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}><CircularProgress /></Box>}
            {results && (
              <Grid container spacing={2}>
                <Grid item xs={12}>
                  <Card component={Paper} elevation={3} sx={{ borderRadius: 2 }}>
                    <CardContent>
                      <Typography variant="h6">Performance Report</Typography>
                      <Typography>Final Value: ${Number(results.final_portfolio_value).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</Typography>
                      <Typography sx={{ color: results.profit_percent >= 0 ? 'green' : 'red' }}>
                        Profit: {results.profit_percent.toFixed(2)}%
                      </Typography>
                      <Typography>Max Drawdown: {results.max_drawdown_percent.toFixed(2)}%</Typography>
                    </CardContent>
                  </Card>
                </Grid>
                <Grid item xs={12}>
                  <Card component={Paper} elevation={3} sx={{ borderRadius: 2 }}>
                    <CardContent>
                      <Typography variant="h6">Portfolio Value Over Time</Typography>
                      <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={results.history}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" /><YAxis domain={['auto', 'auto']} tickFormatter={(tick) => `$${(tick/1000).toFixed(0)}k`} /><Tooltip formatter={(value) => `$${value.toLocaleString()}`} /><Legend /><Line type="monotone" dataKey="value" name="Portfolio Value" stroke="#8884d8" dot={false} /></LineChart>
                      </ResponsiveContainer>
                    </CardContent>
                  </Card>
                </Grid>
                <Grid item xs={12}>
                  <Card component={Paper} elevation={3} sx={{ borderRadius: 2 }}>
                    <CardContent>
                      <Typography variant="h6">Agent's Trade Log & Reasoning</Typography>
                      {results.trades.length > 0 ? results.trades.map((trade, index) => (
                        <Paper key={index} elevation={1} sx={{ p: 2, my: 1, bgcolor: trade.type === 'BUY' ? '#e8f5e9' : '#ffebee' }}>
                          <Typography variant="subtitle1" sx={{ fontWeight: 'bold' }}>{trade.date}: {trade.type} {trade.quantity} {trade.ticker} @ ${trade.price.toFixed(2)}</Typography>
                          <Typography variant="body2" sx={{ fontStyle: 'italic', color: '#555' }}>"{trade.reason}"</Typography>
                        </Paper>
                      )) : <Typography>No trades were executed by the agent.</Typography>}
                    </CardContent>
                  </Card>
                </Grid>
              </Grid>
            )}
          </Grid>
        </Grid>
      </Container>
    </>
  );
}

export default App;