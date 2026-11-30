"""
Modified SDLog architecture: CodeBERT + Residual BiLSTM Head + Class-Weighted Focal Loss.

Addresses two empirically observed failure modes of baseline SDLog (CodeBERT + Linear + CE):
1. Class imbalance (~87% 'O' tokens) causing conservative predictions and low Recall
   on unseen domains -> mitigated by Class-Weighted Focal Loss (up-weighting sensitive
   B-*/I-* classes and focusing on hard boundary tokens).
2. Independent per-token linear projection ignoring sequential IOB transitions
   (e.g. `euid:` vs `0` boundary shift) -> mitigated by a Residual BiLSTM + LayerNorm
   sequence layer on top of CodeBERT hidden states.
"""

from typing import Optional
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import RobertaConfig, RobertaModel, RobertaPreTrainedModel
from transformers.modeling_outputs import TokenClassifierOutput


class SDLogModifiedConfig(RobertaConfig):
    def __init__(
        self,
        bilstm_hidden: int = 256,
        focal_gamma: float = 1.5,
        sensitive_weight: float = 2.5,
        o_label_id: int = 7,
        class_weights: Optional[list] = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.bilstm_hidden = bilstm_hidden
        self.focal_gamma = focal_gamma
        self.sensitive_weight = sensitive_weight
        self.o_label_id = o_label_id
        self.class_weights = class_weights


class SDLogModifiedForTokenClassification(RobertaPreTrainedModel):
    config_class = SDLogModifiedConfig

    def __init__(self, config: SDLogModifiedConfig):
        super().__init__(config)
        self.num_labels = config.num_labels
        self.roberta = RobertaModel(config, add_pooling_layer=False)

        drop_p = (
            config.classifier_dropout
            if getattr(config, "classifier_dropout", None) is not None
            else config.hidden_dropout_prob
        )
        self.dropout = nn.Dropout(drop_p)
        self.bilstm = nn.LSTM(
            input_size=config.hidden_size,
            hidden_size=config.bilstm_hidden,
            num_layers=1,
            batch_first=True,
            bidirectional=True,
        )
        self.proj = nn.Linear(config.bilstm_hidden * 2, config.hidden_size)
        self.norm = nn.LayerNorm(config.hidden_size)
        self.classifier = nn.Linear(config.hidden_size, config.num_labels)

        if config.class_weights is not None and len(config.class_weights) == config.num_labels:
            weights = torch.tensor(config.class_weights, dtype=torch.float32)
        else:
            weights = torch.full((config.num_labels,), float(config.sensitive_weight), dtype=torch.float32)
            if 0 <= config.o_label_id < config.num_labels:
                weights[config.o_label_id] = 1.0
        self.register_buffer("loss_weights", weights, persistent=True)
        self.focal_gamma = float(config.focal_gamma)

        self.post_init()

    def forward(
        self,
        input_ids: Optional[torch.Tensor] = None,
        attention_mask: Optional[torch.Tensor] = None,
        token_type_ids: Optional[torch.Tensor] = None,
        position_ids: Optional[torch.Tensor] = None,
        head_mask: Optional[torch.Tensor] = None,
        inputs_embeds: Optional[torch.Tensor] = None,
        labels: Optional[torch.Tensor] = None,
        output_attentions: Optional[bool] = None,
        output_hidden_states: Optional[bool] = None,
        return_dict: Optional[bool] = None,
    ):
        return_dict = return_dict if return_dict is not None else self.config.use_return_dict

        outputs = self.roberta(
            input_ids,
            attention_mask=attention_mask,
            token_type_ids=token_type_ids,
            position_ids=position_ids,
            head_mask=head_mask,
            inputs_embeds=inputs_embeds,
            output_attentions=output_attentions,
            output_hidden_states=output_hidden_states,
            return_dict=return_dict,
        )
        seq_out = outputs[0]
        seq_in = self.dropout(seq_out)

        if attention_mask is not None:
            lengths = attention_mask.long().sum(dim=1).clamp(min=1).cpu()
            with torch.amp.autocast("cuda", enabled=False):
                lstm_dtype = self.bilstm.weight_ih_l0.dtype
                packed = nn.utils.rnn.pack_padded_sequence(
                    seq_in.to(lstm_dtype), lengths, batch_first=True, enforce_sorted=False
                )
                packed_out, _ = self.bilstm(packed)
                lstm_out, _ = nn.utils.rnn.pad_packed_sequence(
                    packed_out, batch_first=True, total_length=seq_out.size(1)
                )
            lstm_out = lstm_out.to(seq_out.dtype)
        else:
            with torch.amp.autocast("cuda", enabled=False):
                lstm_dtype = self.bilstm.weight_ih_l0.dtype
                lstm_out, _ = self.bilstm(seq_in.to(lstm_dtype))
            lstm_out = lstm_out.to(seq_out.dtype)

        hidden = self.norm(seq_out + self.dropout(self.proj(lstm_out)))
        logits = self.classifier(self.dropout(hidden))

        loss = None
        if labels is not None:
            active_mask = labels.view(-1) != -100
            if active_mask.any():
                active_logits = logits.view(-1, self.num_labels)[active_mask].float()
                active_labels = labels.view(-1)[active_mask]
                log_probs = F.log_softmax(active_logits, dim=-1)
                probs = log_probs.exp()
                target_log_probs = log_probs.gather(1, active_labels.unsqueeze(1)).squeeze(1)
                target_probs = probs.gather(1, active_labels.unsqueeze(1)).squeeze(1)
                focal = (1.0 - target_probs).clamp(min=0.0).pow(self.focal_gamma)
                alpha = self.loss_weights.to(active_logits.device)[active_labels]
                loss = -(alpha * focal * target_log_probs).mean()
            else:
                loss = logits.sum() * 0.0

        if not return_dict:
            output = (logits,) + outputs[2:]
            return ((loss,) + output) if loss is not None else output

        return TokenClassifierOutput(
            loss=loss,
            logits=logits,
            hidden_states=outputs.hidden_states,
            attentions=outputs.attentions,
        )
