use std::fmt;

use serde::Serialize;

#[cfg(feature = "live-model")]
use strands::context_manager::ContextManagerStrategy;
#[cfg(feature = "live-model")]
use strands::tools::ToolSource;
#[cfg(feature = "live-model")]
use strands::{Agent, AgentConfig, ModelSource, SessionManager};
#[cfg(feature = "live-model")]
use strands_harness::{
    BuiltinToolsOption, HarnessAgentOptions, MemoryOption, SessionOption, SkillsOption,
    create_harness,
};

pub const DEFAULT_BEDROCK_MODEL_ID: &str = "global.anthropic.claude-opus-5-5";
pub const DEFAULT_ANTHROPIC_MODEL_ID: &str = "claude-opus-5-5";
pub const DEFAULT_OPENAI_MODEL_ID: &str = "gpt-5.6-sol";
pub const DEFAULT_OPENROUTER_MODEL_ID: &str = "openai/gpt-4o-mini";
pub const DEFAULT_OLLAMA_MODEL_ID: &str = "llama3.2";
pub const DEFAULT_OPENROUTER_BASE_URL: &str = "https://openrouter.ai/api/v1";
pub const DEFAULT_OLLAMA_BASE_URL: &str = "http://127.0.0.1:11434/v1";

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Implementation {
    Harness,
    Sdk,
}

impl Implementation {
    pub fn from_lookup(
        mut lookup: impl FnMut(&str) -> Option<String>,
    ) -> Result<Self, ConfigError> {
        match lookup("STRANDS_IMPLEMENTATION")
            .unwrap_or_else(|| "harness".to_owned())
            .trim()
            .to_ascii_lowercase()
            .as_str()
        {
            "harness" => Ok(Self::Harness),
            "sdk" => Ok(Self::Sdk),
            value => Err(ConfigError(format!(
                "STRANDS_IMPLEMENTATION must be harness or sdk, got {value:?}"
            ))),
        }
    }

    pub fn from_env() -> Result<Self, ConfigError> {
        Self::from_lookup(|name| std::env::var(name).ok())
    }
}

impl fmt::Display for Implementation {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::Harness => "harness",
            Self::Sdk => "sdk",
        })
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum ModelProvider {
    Bedrock,
    Anthropic,
    OpenAi,
    OpenRouter,
    Ollama,
}

impl ModelProvider {
    fn parse(value: &str) -> Result<Self, ConfigError> {
        match value.trim().to_ascii_lowercase().as_str() {
            "bedrock" => Ok(Self::Bedrock),
            "anthropic" => Ok(Self::Anthropic),
            "openai" => Ok(Self::OpenAi),
            "openrouter" => Ok(Self::OpenRouter),
            "ollama" => Ok(Self::Ollama),
            value => Err(ConfigError(format!(
                "MODEL_PROVIDER must be bedrock, anthropic, openai, openrouter, or ollama, got {value:?}"
            ))),
        }
    }

    fn default_model_id(self) -> &'static str {
        match self {
            Self::Bedrock => DEFAULT_BEDROCK_MODEL_ID,
            Self::Anthropic => DEFAULT_ANTHROPIC_MODEL_ID,
            Self::OpenAi => DEFAULT_OPENAI_MODEL_ID,
            Self::OpenRouter => DEFAULT_OPENROUTER_MODEL_ID,
            Self::Ollama => DEFAULT_OLLAMA_MODEL_ID,
        }
    }

    fn default_base_url(self) -> Option<&'static str> {
        match self {
            Self::OpenRouter => Some(DEFAULT_OPENROUTER_BASE_URL),
            Self::Ollama => Some(DEFAULT_OLLAMA_BASE_URL),
            _ => None,
        }
    }

    #[cfg(feature = "live-model")]
    fn harness_prefix(self) -> Option<&'static str> {
        match self {
            Self::Bedrock => Some("bedrock"),
            Self::Anthropic => Some("anthropic"),
            Self::OpenAi => Some("openai"),
            Self::OpenRouter | Self::Ollama => None,
        }
    }
}

impl fmt::Display for ModelProvider {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::Bedrock => "bedrock",
            Self::Anthropic => "anthropic",
            Self::OpenAi => "openai",
            Self::OpenRouter => "openrouter",
            Self::Ollama => "ollama",
        })
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct ModelSettings {
    pub provider: ModelProvider,
    pub model_id: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub base_url: Option<String>,
}

impl ModelSettings {
    pub fn from_env() -> Result<Self, ConfigError> {
        Self::from_lookup(|name| std::env::var(name).ok())
    }

    pub fn from_lookup(
        mut lookup: impl FnMut(&str) -> Option<String>,
    ) -> Result<Self, ConfigError> {
        let provider =
            ModelProvider::parse(lookup("MODEL_PROVIDER").as_deref().unwrap_or("bedrock"))?;
        let model_id = lookup("MODEL_ID")
            .or_else(|| {
                (provider == ModelProvider::Bedrock)
                    .then(|| lookup("BEDROCK_MODEL_ID"))
                    .flatten()
            })
            .unwrap_or_else(|| provider.default_model_id().to_owned());
        if model_id.trim().is_empty() {
            return Err(ConfigError("MODEL_ID cannot be empty".to_owned()));
        }
        let base_url = lookup("MODEL_BASE_URL")
            .filter(|value| !value.trim().is_empty())
            .or_else(|| provider.default_base_url().map(str::to_owned));
        if provider == ModelProvider::Bedrock && base_url.is_some() {
            return Err(ConfigError(
                "MODEL_BASE_URL is not used for Bedrock; configure the AWS SDK endpoint instead"
                    .to_owned(),
            ));
        }

        Ok(Self {
            provider,
            model_id,
            base_url,
        })
    }

    #[cfg(any(feature = "openai", test))]
    fn compatible_api_key_from_lookup(
        &self,
        mut lookup: impl FnMut(&str) -> Option<String>,
    ) -> Result<Option<String>, ConfigError> {
        match self.provider {
            ModelProvider::OpenRouter => lookup("OPENROUTER_API_KEY")
                .filter(|value| !value.trim().is_empty())
                .map(Some)
                .ok_or_else(|| {
                    ConfigError(
                        "OPENROUTER_API_KEY is required when MODEL_PROVIDER=openrouter".to_owned(),
                    )
                }),
            ModelProvider::Ollama => Ok(Some(
                lookup("OLLAMA_API_KEY")
                    .filter(|value| !value.trim().is_empty())
                    .unwrap_or_else(|| "ollama".to_owned()),
            )),
            _ => Ok(None),
        }
    }

    #[cfg(feature = "live-model")]
    fn harness_model(&self) -> strands::Result<ModelSource> {
        if self.base_url.is_none()
            && let Some(prefix) = self.provider.harness_prefix()
        {
            let model_id = self
                .model_id
                .strip_prefix(&format!("{prefix}/"))
                .unwrap_or(&self.model_id);
            return Ok(format!("{prefix}/{model_id}").into());
        }
        self.sdk_model()
    }

    #[cfg(feature = "live-model")]
    fn sdk_model(&self) -> strands::Result<ModelSource> {
        match self.provider {
            ModelProvider::Bedrock => self.bedrock_model(),
            ModelProvider::Anthropic => self.anthropic_model(),
            ModelProvider::OpenAi | ModelProvider::OpenRouter | ModelProvider::Ollama => {
                self.openai_compatible_model()
            }
        }
    }

    #[cfg(feature = "live-model")]
    #[allow(
        dead_code,
        reason = "used when a selected provider feature is not compiled"
    )]
    fn provider_disabled(&self, feature: &str) -> strands::Error {
        strands::Error::other(format!(
            "MODEL_PROVIDER={} requires `cargo run --features {feature} ...`",
            self.provider
        ))
    }

    #[cfg(feature = "live-model")]
    fn bedrock_model(&self) -> strands::Result<ModelSource> {
        #[cfg(feature = "bedrock")]
        {
            use strands::models::bedrock::BedrockModel;

            Ok(BedrockModel::builder()
                .model_id(self.model_id.clone())
                .max_tokens(1024)
                .temperature(0.2)
                .maybe_region(std::env::var("AWS_REGION").ok())
                .build()
                .into())
        }
        #[cfg(not(feature = "bedrock"))]
        {
            Err(self.provider_disabled("bedrock"))
        }
    }

    #[cfg(feature = "live-model")]
    fn anthropic_model(&self) -> strands::Result<ModelSource> {
        #[cfg(feature = "anthropic")]
        {
            use strands::models::anthropic::{
                AnthropicClientConfig, AnthropicModel, AnthropicModelOptions,
            };

            let client_config = self.base_url.as_ref().map(|base_url| {
                AnthropicClientConfig::builder()
                    .base_url(base_url.clone())
                    .build()
            });
            Ok(AnthropicModel::new(AnthropicModelOptions {
                model_id: Some(self.model_id.clone()),
                max_tokens: Some(1024),
                temperature: Some(0.2),
                client_config,
                ..Default::default()
            })?
            .into())
        }
        #[cfg(not(feature = "anthropic"))]
        {
            Err(self.provider_disabled("anthropic"))
        }
    }

    #[cfg(feature = "live-model")]
    fn openai_compatible_model(&self) -> strands::Result<ModelSource> {
        #[cfg(feature = "openai")]
        {
            use strands::models::openai::{
                OpenAIApi, OpenAIClientConfig, OpenAIModel, OpenAIModelOptions,
            };

            let api_key = self
                .compatible_api_key_from_lookup(|name| std::env::var(name).ok())
                .map_err(strands::Error::other)?;
            let client_config = self.base_url.as_ref().map(|base_url| {
                OpenAIClientConfig::builder()
                    .base_url(base_url.clone())
                    .build()
            });
            let api = if matches!(
                self.provider,
                ModelProvider::OpenRouter | ModelProvider::Ollama
            ) {
                OpenAIApi::Chat
            } else {
                OpenAIApi::Responses
            };
            Ok(OpenAIModel::new(OpenAIModelOptions {
                api,
                model_id: Some(self.model_id.clone()),
                max_tokens: Some(1024),
                temperature: Some(0.2),
                api_key: api_key.map(Into::into),
                client_config,
                ..Default::default()
            })?
            .into())
        }
        #[cfg(not(feature = "openai"))]
        {
            Err(self.provider_disabled("openai"))
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConfigError(String);

impl fmt::Display for ConfigError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

impl std::error::Error for ConfigError {}

#[cfg(feature = "live-model")]
pub struct WorkshopAgentOptions {
    pub instructions: String,
    pub model: Option<ModelSource>,
    pub tools: Vec<ToolSource>,
    pub session_manager: Option<SessionManager>,
    pub context_manager: ContextManagerStrategy,
}

#[cfg(feature = "live-model")]
impl WorkshopAgentOptions {
    pub fn new(instructions: impl Into<String>) -> Self {
        Self {
            instructions: instructions.into(),
            model: None,
            tools: Vec::new(),
            session_manager: None,
            context_manager: ContextManagerStrategy::Auto,
        }
    }

    pub fn model(mut self, model: impl Into<ModelSource>) -> Self {
        self.model = Some(model.into());
        self
    }

    pub fn tools(mut self, tools: impl IntoIterator<Item = impl Into<ToolSource>>) -> Self {
        self.tools.extend(tools.into_iter().map(Into::into));
        self
    }

    pub fn session_manager(mut self, session_manager: SessionManager) -> Self {
        self.session_manager = Some(session_manager);
        self
    }

    pub fn context_manager(mut self, context_manager: ContextManagerStrategy) -> Self {
        self.context_manager = context_manager;
        self
    }
}

#[cfg(feature = "live-model")]
pub async fn create_workshop_agent(options: WorkshopAgentOptions) -> strands::Result<Agent> {
    let implementation = Implementation::from_env().map_err(strands::Error::other)?;
    let settings = options
        .model
        .is_none()
        .then(ModelSettings::from_env)
        .transpose()
        .map_err(strands::Error::other)?;
    let WorkshopAgentOptions {
        instructions,
        model,
        tools,
        session_manager,
        context_manager,
    } = options;

    if let Some(settings) = settings.as_ref() {
        eprintln!(
            "assembly={implementation} provider={} model={}",
            settings.provider, settings.model_id
        );
    } else {
        eprintln!("assembly={implementation} provider=provided-model");
    }

    match implementation {
        Implementation::Harness => {
            // workshop-region harness-assembly:start
            let model = match model {
                Some(model) => model,
                None => settings
                    .as_ref()
                    .expect("settings exist when no model override is provided")
                    .harness_model()?,
            };
            let harness_options = HarnessAgentOptions {
                model: Some(model),
                instructions: Some(instructions),
                tools,
                builtin_tools: Some(BuiltinToolsOption::List(Vec::new())),
                background_tasks: Some(false.into()),
                context_manager: Some(context_manager),
                session: Some(SessionOption::Off),
                skills: Some(SkillsOption::Off),
                memory: Some(MemoryOption::Off),
                builtin_plugins: Some(Vec::new()),
                printer: Some(false),
                session_manager,
                ..Default::default()
            };
            let agent = create_harness(harness_options).await?;
            // workshop-region harness-assembly:end
            Ok(agent)
        }
        Implementation::Sdk => {
            // workshop-region sdk-assembly:start
            let model = match model {
                Some(model) => model,
                None => settings
                    .as_ref()
                    .expect("settings exist when no model override is provided")
                    .sdk_model()?,
            };
            let agent = Agent::new(AgentConfig {
                model: Some(model),
                system_prompt: Some(instructions.into()),
                tools,
                context_manager: Some(context_manager),
                printer: Some(false),
                session_manager,
                ..Default::default()
            })?;
            // workshop-region sdk-assembly:end
            Ok(agent)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{
        DEFAULT_BEDROCK_MODEL_ID, DEFAULT_OLLAMA_BASE_URL, DEFAULT_OPENROUTER_BASE_URL,
        Implementation, ModelProvider, ModelSettings,
    };

    #[test]
    fn harness_is_the_default_implementation() {
        assert_eq!(
            Implementation::from_lookup(|_| None).unwrap(),
            Implementation::Harness
        );
        assert_eq!(
            Implementation::from_lookup(|name| {
                (name == "STRANDS_IMPLEMENTATION").then(|| "sdk".to_owned())
            })
            .unwrap(),
            Implementation::Sdk
        );

        let model = ModelSettings::from_lookup(|_| None).unwrap();
        assert_eq!(model.provider, ModelProvider::Bedrock);
        assert_eq!(model.model_id, DEFAULT_BEDROCK_MODEL_ID);
        assert_eq!(DEFAULT_BEDROCK_MODEL_ID, "global.anthropic.claude-opus-5-5");
    }

    #[test]
    fn provider_settings_are_injectable_and_provider_neutral() {
        let settings = ModelSettings::from_lookup(|name| match name {
            "MODEL_PROVIDER" => Some("openrouter".to_owned()),
            "MODEL_ID" => Some("anthropic/claude-sonnet-4.6".to_owned()),
            _ => None,
        })
        .unwrap();
        assert_eq!(settings.provider, ModelProvider::OpenRouter);
        assert_eq!(settings.model_id, "anthropic/claude-sonnet-4.6");
        assert_eq!(
            settings.base_url.as_deref(),
            Some(DEFAULT_OPENROUTER_BASE_URL)
        );

        let ollama = ModelSettings::from_lookup(|name| {
            (name == "MODEL_PROVIDER").then(|| "ollama".to_owned())
        })
        .unwrap();
        assert_eq!(ollama.provider, ModelProvider::Ollama);
        assert_eq!(ollama.base_url.as_deref(), Some(DEFAULT_OLLAMA_BASE_URL));
        assert_eq!(
            ollama
                .compatible_api_key_from_lookup(|name| {
                    (name == "OPENAI_API_KEY").then(|| "wrong-secret".to_owned())
                })
                .unwrap()
                .as_deref(),
            Some("ollama")
        );

        assert!(
            settings
                .compatible_api_key_from_lookup(|name| {
                    (name == "OPENAI_API_KEY").then(|| "wrong-secret".to_owned())
                })
                .is_err()
        );
        assert_eq!(
            settings
                .compatible_api_key_from_lookup(|name| {
                    (name == "OPENROUTER_API_KEY").then(|| "router-secret".to_owned())
                })
                .unwrap()
                .as_deref(),
            Some("router-secret")
        );
    }

    #[test]
    fn invalid_assembly_and_bedrock_endpoint_fail_closed() {
        assert!(Implementation::from_lookup(|_| Some("magic".to_owned())).is_err());
        assert!(
            ModelSettings::from_lookup(|name| match name {
                "MODEL_PROVIDER" => Some("bedrock".to_owned()),
                "MODEL_BASE_URL" => Some("https://example.invalid".to_owned()),
                _ => None,
            })
            .is_err()
        );
    }
}
